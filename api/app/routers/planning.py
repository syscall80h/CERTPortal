from datetime import date

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import Field
from sqlalchemy import delete, select, tuple_
from sqlalchemy.exc import IntegrityError

from app.models import PlanningTask, TaskType, User
from app.schemas import ApiModel
from app.security.deps import AdminUser, AnalystUser, CurrentUser, DbSession, LeadUser, client_ip, has_role
from app.services import audit
from app.services.holidays import french_holidays
from app.services.palette import PALETTE

router = APIRouter(tags=["planning"])

MAX_CELLS = 2000


class TaskTypeOut(ApiModel):
    id: int
    key: str | None
    name: str
    short_label: str
    color: str
    tentative_color: str | None
    is_active: bool
    sort_order: int


class TaskTypeIn(ApiModel):
    name: str = Field(min_length=1, max_length=80)
    short_label: str = Field(min_length=1, max_length=4)
    color: str
    tentative_color: str | None = None
    is_active: bool = True
    sort_order: int = 0


class Holiday(ApiModel):
    day: date
    name: str


class PlanningMember(ApiModel):
    id: int
    display_name: str
    avatar_color: str
    planning_order: int


class PlanningCell(ApiModel):
    user_id: int
    day: date


class PlanningTaskOut(PlanningCell):
    task_type_id: int
    confirmed: bool
    note: str


class Planning(ApiModel):
    year: int
    holidays: list[Holiday]
    members: list[PlanningMember]
    tasks: list[PlanningTaskOut]


class SetCells(ApiModel):
    cells: list[PlanningCell] = Field(min_length=1, max_length=MAX_CELLS)
    task_type_id: int
    confirmed: bool = False
    note: str = Field(default="", max_length=200)


class CellsOnly(ApiModel):
    cells: list[PlanningCell] = Field(min_length=1, max_length=MAX_CELLS)


class ConfirmCells(CellsOnly):
    confirmed: bool = True


# ---- Task types ----------------------------------------------------------------------------


def _check_colors(body: TaskTypeIn) -> None:
    for value in (body.color, body.tentative_color):
        if value is not None and value not in PALETTE:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Colour must be one of {', '.join(PALETTE)}")


@router.get("/task-types")
def list_task_types(_: CurrentUser, db: DbSession) -> list[TaskTypeOut]:
    return [TaskTypeOut.model_validate(item) for item in db.scalars(select(TaskType).order_by(TaskType.sort_order, TaskType.name))]


@router.post("/task-types", status_code=status.HTTP_201_CREATED)
def create_task_type(body: TaskTypeIn, request: Request, actor: AdminUser, db: DbSession) -> TaskTypeOut:
    _check_colors(body)
    task_type = TaskType(**body.model_dump())
    db.add(task_type)
    audit.record(db, "task_type.created", actor, client_ip(request), name=body.name)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A task type with this name already exists") from None
    return TaskTypeOut.model_validate(task_type)


@router.put("/task-types/{type_id}")
def update_task_type(type_id: int, body: TaskTypeIn, request: Request, actor: AdminUser, db: DbSession) -> TaskTypeOut:
    _check_colors(body)
    task_type = db.get(TaskType, type_id)
    if task_type is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task type not found")
    audit.record(db, "task_type.updated", actor, client_ip(request), name=body.name)
    for field, value in body.model_dump().items():
        setattr(task_type, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A task type with this name already exists") from None
    return TaskTypeOut.model_validate(task_type)


# ---- Planning ------------------------------------------------------------------------------


@router.get("/planning")
def get_planning(_: CurrentUser, db: DbSession, year: int = Query(ge=2000, le=2100)) -> Planning:
    members = db.scalars(
        select(User).where(User.auth_source == "ldap", User.is_active.is_(True)).order_by(User.planning_order, User.display_name)
    )
    tasks = db.scalars(select(PlanningTask).where(PlanningTask.day >= date(year, 1, 1), PlanningTask.day <= date(year, 12, 31)))
    return Planning(
        year=year,
        holidays=[Holiday(day=day, name=name) for day, name in sorted(french_holidays(year).items())],
        members=[PlanningMember.model_validate(member) for member in members],
        tasks=[PlanningTaskOut.model_validate(task) for task in tasks],
    )


def _validate_cells(db: DbSession, actor: User, cells: list[PlanningCell]) -> dict[tuple[int, date], PlanningTask]:
    """Checks the cells are plannable and the actor may touch them. Returns existing tasks by cell."""
    user_ids = {cell.user_id for cell in cells}
    if not has_role(actor, "lead") and user_ids != {actor.id}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only plan your own column")
    members = {user.id: user for user in db.scalars(select(User).where(User.id.in_(user_ids)))}
    for user_id in user_ids:
        member = members.get(user_id)
        if member is None or member.auth_source != "ldap" or not member.is_active:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown or inactive member {user_id}")
    for cell in cells:
        if cell.day.weekday() >= 5:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{cell.day} is a weekend day")
        if cell.day in french_holidays(cell.day.year):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{cell.day} is a public holiday")
    keys = {(cell.user_id, cell.day) for cell in cells}
    existing = db.scalars(select(PlanningTask).where(tuple_(PlanningTask.user_id, PlanningTask.day).in_(list(keys))))
    found = {(task.user_id, task.day): task for task in existing}
    if not has_role(actor, "lead") and any(task.confirmed for task in found.values()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "A confirmed day can only be changed by a lead")
    return found


@router.put("/planning/cells")
def set_cells(body: SetCells, actor: AnalystUser, db: DbSession) -> list[PlanningTaskOut]:
    task_type = db.get(TaskType, body.task_type_id)
    if task_type is None or not task_type.is_active:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown or inactive task type")
    if body.confirmed and not has_role(actor, "lead"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only a lead can confirm a task")
    existing = _validate_cells(db, actor, body.cells)
    saved: list[PlanningTask] = []
    for cell in {(cell.user_id, cell.day) for cell in body.cells}:
        task = existing.get(cell) or PlanningTask(user_id=cell[0], day=cell[1])
        task.task_type_id = task_type.id
        task.confirmed = body.confirmed
        task.note = body.note.strip()
        task.updated_by_id = actor.id
        db.add(task)
        saved.append(task)
    db.commit()
    return [PlanningTaskOut.model_validate(task) for task in sorted(saved, key=lambda task: (task.day, task.user_id))]


@router.post("/planning/clear", status_code=status.HTTP_204_NO_CONTENT)
def clear_cells(body: CellsOnly, actor: AnalystUser, db: DbSession) -> None:
    existing = _validate_cells(db, actor, body.cells)
    if existing:
        db.execute(delete(PlanningTask).where(PlanningTask.id.in_([task.id for task in existing.values()])))
    db.commit()


@router.post("/planning/confirm")
def confirm_cells(body: ConfirmCells, actor: LeadUser, db: DbSession) -> list[PlanningTaskOut]:
    existing = _validate_cells(db, actor, body.cells)
    for task in existing.values():
        task.confirmed = body.confirmed
        task.updated_by_id = actor.id
    db.commit()
    return [PlanningTaskOut.model_validate(task) for task in sorted(existing.values(), key=lambda task: (task.day, task.user_id))]


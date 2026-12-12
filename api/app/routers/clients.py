from fastapi import APIRouter, HTTPException, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Client, Contact
from app.schemas import ApiModel
from app.security.deps import AnalystUser, CurrentUser, DbSession, LeadUser

router = APIRouter(tags=["clients"])


class ContactOut(ApiModel):
    id: int
    client_id: int
    name: str
    title: str | None
    email: str | None
    phone: str | None


class ClientOut(ApiModel):
    id: int
    name: str
    contacts: list[ContactOut]


class ClientIn(ApiModel):
    name: str = Field(min_length=1, max_length=200)


class ContactIn(ApiModel):
    client_id: int
    name: str = Field(min_length=1, max_length=200)
    title: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)


def _client_name_taken(db: DbSession, name: str, exclude_id: int | None = None) -> bool:
    query = select(Client.id).where(Client.name.ilike(name))
    if exclude_id is not None:
        query = query.where(Client.id != exclude_id)
    return db.scalar(query) is not None


@router.get("/clients")
def list_clients(_: CurrentUser, db: DbSession) -> list[ClientOut]:
    clients = db.scalars(select(Client).options(selectinload(Client.contacts)).order_by(Client.name))
    return [ClientOut.model_validate(client) for client in clients]


# Analysts open cases, so they can add the client a new case belongs to.
@router.post("/clients", status_code=status.HTTP_201_CREATED)
def create_client(body: ClientIn, _: AnalystUser, db: DbSession) -> ClientOut:
    name = body.name.strip()
    if _client_name_taken(db, name):
        raise HTTPException(status.HTTP_409_CONFLICT, "This client already exists")
    client = Client(name=name)
    db.add(client)
    db.commit()
    return ClientOut(id=client.id, name=client.name, contacts=[])


@router.patch("/clients/{client_id}")
def rename_client(client_id: int, body: ClientIn, _: LeadUser, db: DbSession) -> ClientOut:
    client = db.get(Client, client_id)
    if client is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Client not found")
    name = body.name.strip()
    if _client_name_taken(db, name, exclude_id=client_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "This client already exists")
    client.name = name
    db.commit()
    return ClientOut.model_validate(client)


@router.post("/contacts", status_code=status.HTTP_201_CREATED)
def create_contact(body: ContactIn, _: LeadUser, db: DbSession) -> ContactOut:
    if db.get(Client, body.client_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown client")
    contact = Contact(**body.model_dump())
    db.add(contact)
    db.commit()
    return ContactOut.model_validate(contact)


@router.put("/contacts/{contact_id}")
def update_contact(contact_id: int, body: ContactIn, _: LeadUser, db: DbSession) -> ContactOut:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact not found")
    if db.get(Client, body.client_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown client")
    for field, value in body.model_dump().items():
        setattr(contact, field, value)
    db.commit()
    return ContactOut.model_validate(contact)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, _: LeadUser, db: DbSession) -> None:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact not found")
    db.delete(contact)
    db.commit()

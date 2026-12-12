from fastapi import APIRouter, FastAPI

from app.routers import auth, cases, clients, members, overview, planning, time_entries

api = APIRouter(prefix="/api")
for module in (auth, members, clients, cases, time_entries, overview, planning):
    api.include_router(module.router)


@api.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def create_app() -> FastAPI:
    app = FastAPI(title="CERTPortal API", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    app.include_router(api)
    return app


app = create_app()

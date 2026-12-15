import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from auth.router import router as auth_router
from auth.service import AuthService
from clients.router import router as clients_router
from common.db.database import SessionLocal, migrate
from common.router import router as common_router
from config import settings
from passes.router import router as passes_router
from passes.service import PassService
from schedule.router import reservations_router
from schedule.router import router as schedule_router
from schedule.service import ScheduleService

api_router = APIRouter(prefix="/api")
front_router = APIRouter(prefix="", tags=["Frontend"])

api_router.include_router(common_router, prefix="", tags=["Common"])
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(passes_router, prefix="/passes", tags=["Passes"])
api_router.include_router(clients_router, prefix="/clients", tags=["Clients"])
api_router.include_router(schedule_router, prefix="/schedule", tags=["Schedule"])
api_router.include_router(
    reservations_router, prefix="/reservations", tags=["Reservations"]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    migrate()
    with SessionLocal() as db:
        PassService(db).seed_pass_types()
        ScheduleService(db).seed()
        auth = AuthService(db)
        if settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD:
            auth.ensure_admin(settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD)
        for trainer in settings.TRAINERS:
            auth.ensure_trainer(
                trainer.email, trainer.password, trainer.first_name, trainer.last_name
            )
    yield


app = FastAPI(title="Vistula Fitness 2026", lifespan=lifespan)

app.include_router(api_router)
app.include_router(front_router)


@front_router.get("/")
def get_front() -> FileResponse:
    return FileResponse(path=(settings.FRONT_DIRECTORY / "index.html"))


if __name__ == "__main__":
    # In production environments, run the app with uvicorn directly instead,
    # this is only for local debugger purposes.
    #
    # For example, in prod use:
    # > uv run uvicorn src.main:app
    # from app root.
    uvicorn.run(app, host="127.0.0.1", port=8000)

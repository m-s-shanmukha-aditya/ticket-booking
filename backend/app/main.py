from fastapi import FastAPI

from app.error_handlers import register_error_handlers
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.events import router as events_router


def create_app() -> FastAPI:
    application = FastAPI()
    register_error_handlers(application)
    application.include_router(auth_router)
    application.include_router(events_router)
    application.include_router(bookings_router)
    return application

app = create_app()
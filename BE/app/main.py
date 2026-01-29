from app.api.router import api_router
from app.core.exceptions import AppError
from app.core.exception_handlers import app_error_handler, unhandled_error_handler
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(
        title="BE API",
        version="0.1.0",
    )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    app.include_router(api_router)

    return app


app = create_app()

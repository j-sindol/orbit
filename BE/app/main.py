from app.api.router import api_router
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(
        title="BE API",
        version="0.1.0",
    )

    app.include_router(api_router)

    return app


app = create_app()

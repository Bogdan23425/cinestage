from fastapi import FastAPI

from cinestage import __version__
from cinestage.api import health


def create_app() -> FastAPI:
    app = FastAPI(title="CineStage", version=__version__)
    app.include_router(health.router)
    return app


app = create_app()

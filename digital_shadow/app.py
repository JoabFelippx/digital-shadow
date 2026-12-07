"""Criação da API e entrega dos arquivos da aplicação web."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .broker import BrokerWorker
from .config import Settings
from .state import TopicState


class TopicSelection(BaseModel):
    topicos: list[str]


def create_app(settings=None, worker_factory=BrokerWorker):
    settings = settings or Settings.from_env()
    state = TopicState(settings.points_ttl, settings.client_ttl)
    worker = worker_factory(settings.broker_uri, state)

    @asynccontextmanager
    async def lifespan(app):
        worker.start()
        try:
            yield
        finally:
            await asyncio.to_thread(worker.stop)

    app = FastAPI(title="Digital Shadow", version=__version__, lifespan=lifespan)
    app.state.topics = state
    app.state.worker = worker
    app.state.settings = settings
    web = settings.root / "web"
    app.mount("/static", StaticFiles(directory=settings.root / "static"), name="static")
    app.mount("/client", StaticFiles(directory=web / "client"), name="client")
    app.mount("/styles", StaticFiles(directory=web / "styles"), name="styles")

    @app.get("/health/live")
    @app.get("/health/ready")
    def health():
        # A página continua disponível sem publicações e durante reconexões.
        return {"status": "ok", "version": __version__, "broker_connected": state.broker_connected}

    @app.get("/topicos")
    def initial_topics():
        return {"topicos": list(settings.initial_topics)}

    @app.put("/topicos/{client}")
    def select_topics(client: str, selection: TopicSelection):
        try:
            return {"topicos": state.select(client, selection.topicos)}
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    @app.get("/ponto")
    def points(cliente: str | None = None):
        return state.snapshot(cliente)

    @app.get("/")
    def index():
        return FileResponse(web / "index.html")

    @app.get("/pyscript.json")
    def pyscript_config():
        return FileResponse(web / "pyscript.json")

    @app.get("/cena.py")
    def browser_entry():
        return FileResponse(settings.root / "cena.py")

    return app


app = create_app()

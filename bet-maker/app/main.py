from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.db.session import SessionLocal
from app.services.bootstrap import ensure_default_limit_profile
from app.workers.runtime import WorkerRuntime


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with SessionLocal() as session:
        await ensure_default_limit_profile(session)
        await session.commit()

    worker_runtime = WorkerRuntime()
    await worker_runtime.start()
    app.state.worker_runtime = worker_runtime

    try:
        yield
    finally:
        await worker_runtime.stop()


app = FastAPI(title='bet-maker', version='0.1.0', lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(api_router)


@app.get('/health')
async def health() -> dict[str, str]:
    return {'status': 'ok'}

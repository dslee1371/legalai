from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from backend.app.routers import documents, chat
from backend.app.services.elastic import ensure_index


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_index()
    except Exception as e:
        print(f"[WARN] Elasticsearch index 생성 실패 (나중에 재시도됨): {e}")
    yield


app = FastAPI(
    title="Legal RAG API",
    description="법률 문서 RAG 시스템 - 용역 계약서 분석",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(chat.router)

frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(frontend_dir / "static")), name="static")


@app.get("/")
async def serve_frontend():
    return FileResponse(str(frontend_dir / "index.html"))

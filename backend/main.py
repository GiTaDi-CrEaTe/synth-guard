import logging
import os
import re
import uuid
from pathlib import Path
from typing import Any

from core.processor import MediaForensicProcessor
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Configure structured logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("synth-guard")

app = FastAPI(
    title="SYNTH-GUARD Forensic Engine",
    version="1.0.0",
    description="Multi-Modal Deepfake & Synthetic Media Forensic Engine (ISO/IEC 27037 Compliant)"
)

# CORS Configuration
cors_origins_env = os.getenv("CORS_ORIGINS", "*")
if cors_origins_env.strip() == "*":
    origins = ["*"]
    allow_credentials = False
else:
    origins = [orig.strip() for orig in cors_origins_env.split(",") if orig.strip()]
    allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# File and Directory Management
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = os.getenv("UPLOAD_DIR", str(BASE_DIR / "data" / "uploads"))
PROCESSED_DIR = os.getenv("PROCESSED_DIR", str(BASE_DIR / "data" / "processed"))
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "100"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".flv", ".ts"}


def sanitize_filename(filename: str) -> str:
    """Strips path traversal elements and unwanted characters."""
    base = os.path.basename(filename)
    return re.sub(r"[^a-zA-Z0-9_.-]", "_", base)


def get_engine_info() -> dict[str, Any]:
    return {
        "status": "online",
        "engine": "SYNTH-GUARD Forensic Engine",
        "version": "1.0.0",
        "endpoints": {
            "health": ["/health", "/api/health"],
            "analyze": ["/analyze", "/api/analyze"]
        },
        "limits": {
            "max_upload_size_mb": MAX_UPLOAD_SIZE_MB,
            "allowed_extensions": sorted(ALLOWED_EXTENSIONS)
        }
    }


@app.get("/health")
@app.get("/api/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": "synth-guard-api",
        "version": "1.0.0",
        "engine_ready": True,
        "max_upload_size_mb": MAX_UPLOAD_SIZE_MB,
        "supported_formats": sorted(ALLOWED_EXTENSIONS)
    }


@app.get("/api")
@app.get("/api/info")
def api_info() -> dict[str, Any]:
    return get_engine_info()


@app.post("/analyze")
@app.post("/api/analyze")
def analyze_video(file: UploadFile) -> dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    session_id = str(uuid.uuid4())
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    safe_name = sanitize_filename(file.filename)
    file_path = os.path.join(UPLOAD_DIR, f"{session_id}_{safe_name}")

    total_bytes = 0
    chunk_size = 64 * 1024  # 64 KB chunks

    try:
        with open(file_path, "wb") as buffer:
            while True:
                chunk = file.file.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_SIZE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum allowed size of {MAX_UPLOAD_SIZE_MB}MB."
                    )
                buffer.write(chunk)

        if total_bytes == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes).")

        logger.info(
            "Starting forensic audit session=%s file=%s size=%.2fMB",
            session_id, safe_name, total_bytes / (1024 * 1024)
        )

        processor = MediaForensicProcessor(file_path, PROCESSED_DIR)
        report = processor.run_full_audit()

        logger.info(
            "Completed audit session=%s verdict=%s score=%.2f latency=%.1fms",
            session_id, report["verdict"], report["combined_score"], report["execution_latency_ms"]
        )

        return {
            "status": "success",
            "session_id": session_id,
            "report": report,
            "metadata": {
                "filename": file.filename,
                "engine": "SYNTH-GUARD Forensic Platform v1.0 (Multi-Modal Signal Suite)"
            }
        }
    except HTTPException:
        raise
    except (ValueError, FileNotFoundError) as e:
        logger.warning("Audit processing error session=%s: %s", session_id, str(e))
        raise HTTPException(status_code=422, detail=f"Media decoding failure: {e!s}") from e
    except Exception as e:
        logger.error("Internal audit failure session=%s: %s", session_id, str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Forensic audit failed: {e!s}") from e
    finally:
        # Clean up uploaded file to prevent disk bloat
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass


# Mount Static Frontend Distribution if built
FRONTEND_DIST = os.getenv(
    "FRONTEND_DIST",
    str(BASE_DIR.parent / "frontend" / "dist")
)
index_html_path = os.path.join(FRONTEND_DIST, "index.html")

if os.path.exists(FRONTEND_DIST) and os.path.exists(index_html_path):
    assets_path = os.path.join(FRONTEND_DIST, "assets")
    if os.path.exists(assets_path):
        app.mount("/assets", StaticFiles(directory=assets_path), name="assets")

    @app.get("/")
    def serve_frontend_root() -> FileResponse:
        return FileResponse(index_html_path)
else:
    @app.get("/")
    def serve_api_root() -> dict[str, Any]:
        return get_engine_info()


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)

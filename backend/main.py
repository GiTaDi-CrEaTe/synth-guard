from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import shutil
import uuid
import os
from core.processor import VideoDemolisher

app = FastAPI(title="SYNTH-GUARD Forensic Engine")

# Enable CORS for our React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "data/uploads"
PROCESSED_DIR = "data/processed"

@app.post("/analyze")
async def analyze_video(file: UploadFile = File(...)):
    session_id = str(uuid.uuid4())
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    file_path = os.path.join(UPLOAD_DIR, f"{session_id}_{file.filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Start the forensic audit
    demolisher = VideoDemolisher(file_path, PROCESSED_DIR)
    report = demolisher.run_full_audit()

    return {
        "status": "success",
        "session_id": session_id,
        "report": report,
        "metadata": {
            "filename": file.filename,
            "engine": "SYNTH-GUARD v1.0 (Heuristic/rPPG)"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
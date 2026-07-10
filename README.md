# 🛰️ SYNTH-GUARD // Deepfake Forensic Engine

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Computer Vision](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)

**SYNTH-GUARD** is a high-performance multimedia OSINT tool designed to detect synthetic media and AI-generated deepfakes. Bypassing standard visual checks, it targets the underlying physical and mathematical inconsistencies that generative AI models leave behind in video and audio files.


### ⚙️ Detection Process

The engine runs a multi-layered analysis to generate a deterministic risk score:

* **Biological (rPPG):** Analyzes pixel variance in the Green channel (remote PhotoPlethysmography) to detect human heartbeats. Synthetic faces typically lack temporally coherent pulse signals.
* **Structural (DCT):** Applies a 2D Discrete Cosine Transform to identify high-frequency "checkerboard" artifacts left by AI upsampling and generation networks.
* **Spectral (Acoustic):** Uses `librosa` feature extraction to detect vocoder flatness and voice-cloning signatures in audio tracks.
* **Metadata Fingerprinting:** Parses file headers via `hachoir` to detect software signatures (e.g., DeepFaceLab, Adobe) and timestamp anomalies.

### 🚀 Local Deployment

#### 1. Start the Backend (FastAPI)
The backend signal processing requires Python 3.13+.
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

#### 2. Start the Frontend (React)
Open a new terminal window. Node.js is required.
```bash
cd frontend
npm install
npm run dev
```

#### 3. Run Analysis & Simulation
1. Access the web interface at `http://localhost:5173`.
2. Generate synthetic payload files for testing using the included simulation scripts:
   ```bash
   python tests/generate_test_video.py
   python tests/generate_suspicious_audio.py
   ```
3. Upload the generated `.mp4` payloads into the frontend to watch the engine map the forgery signatures.

### 💻 Tech Stack
* **Frontend:** React, Tailwind CSS, Recharts, Framer Motion
* **Backend:** FastAPI, Uvicorn, Python-Multipart
* **Signal Processing:** OpenCV (Haar Cascades), SciPy (DCT), Librosa (Audio)
* **Analysis:** Hachoir (Metadata)

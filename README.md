# 🛰️ SYNTH-GUARD // Deepfake Forensic Engine

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Computer Vision](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)

**SYNTH-GUARD** is a high-performance multimedia OSINT tool designed to detect synthetic media and AI-generated deepfakes. Bypassing standard visual checks, it targets the underlying physical and mathematical inconsistencies that generative AI models leave behind in video and audio files.

---

## 🛠️ The Forensic Matrix

The engine runs a multi-layered heuristic analysis to generate a deterministic combined risk score:

1. **Biological (rPPG):** Analyzes pixel variance in the Green channel (remote PhotoPlethysmography) to detect human heartbeats. Synthetic faces lack temporally coherent pulse signals.
2. **Structural (DCT):** Applies a 2D Discrete Cosine Transform to identify "checkerboard" artifacts in the high-frequency domain left by AI upsampling and generation.
3. **Spectral (Acoustic):** Detects vocoder flatness and voice-cloning signatures using Librosa feature extraction.
4. **Metadata Fingerprinting:** Scrapes file headers via Hachoir for software signatures (Adobe, DeepFaceLab, etc.) and timestamp anomalies.

---

## 🚀 Local Deployment
```bash
### 1. Boot the Forensic Core (Backend)
The backend is powered by FastAPI and requires a Python 3.13 environment.

cd backend
python -m venv venv

# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

pip install -r requirements.txt
python main.py

2. Boot the Visual Terminal (Frontend)

The React frontend requires Node.js. Open a new terminal window:
Bash

cd frontend
npm install
npm run dev

3. Run Analysis & Simulation

    Access the terminal at http://localhost:5173.

    Generate synthetic payload videos using the included Python simulation scripts:

        python tests/generate_test_video.py

        python tests/generate_suspicious_audio.py

    Upload the generated .mp4 payloads into the frontend to watch the Forensic Engine map the forgery signatures in real-time.

⚙️ Tech Stack

    Frontend: React, Tailwind CSS, Recharts, Framer Motion

    Backend API: FastAPI, Uvicorn, Python-Multipart

    Signal Processing: OpenCV (Haar Cascades), SciPy (DCT), Librosa (Audio)

    Metadata Analysis: Hachoir

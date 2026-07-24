# SYNTH-GUARD // Deepfake Forensic Engine

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Computer Vision](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)

---

[![SYNTH-GUARD Master Audit](https://github.com/GiTaDi-CrEaTe/synth-guard/actions/workflows/comprehensive-audit.yml/badge.svg?branch=main)](https://github.com/GiTaDi-CrEaTe/synth-guard/actions/workflows/comprehensive-audit.yml)
[![SYNTH-GUARD Backend](https://github.com/GiTaDi-CrEaTe/synth-guard/actions/workflows/python-backend.yml/badge.svg?branch=main)](https://github.com/GiTaDi-CrEaTe/synth-guard/actions/workflows/python-backend.yml)

SYNTH-GUARD is a high-performance multimedia OSINT tool designed to detect synthetic media and AI-generated deepfakes. Bypassing standard visual checks, it targets the underlying physical and mathematical inconsistencies that generative AI models leave behind in video and audio files.

---

## ⚙️ The Mathematical Bases

The engine rejects visual-only analysis in favor of a mathematically deterministic risk score based on three core pillars:

1. **Biological Coherence (rPPG):** Analyzes pixel variance in the Green channel to extract remote PhotoPlethysmography signals. A real human face exhibits a coherent heartbeat sine wave. Deepfakes lack this temporal coherence, triggering measurable variance and entropy spikes.
2. **Structural Artifacts (DCT & FFT):** Applies 2D Discrete Cosine Transforms and Fast Fourier Transforms. AI upsampling (like transposed convolutions in GANs) leaves distinct high-frequency "checkerboard" artifacts in the frequency domain. 
3. **Spectral Forensics:** Utilizes `librosa` feature extraction to detect vocoder flatness, synthetic phase anomalies, and voice-cloning signatures in audio tracks.

## 🚀 Performance Benchmarks (Local Inference)

| Component | Target Artifact | Average Latency | Detection Complexity |
| :--- | :--- | :--- | :--- |
| **rPPG Engine** | Temporal Pulse Variance | ~45ms / frame | $O(N)$ pixel sampling |
| **DCT Matrix** | Spatial High-Frequency | ~12ms / frame | $O(N \log N)$ FFT2 |
| **Spectral** | Vocoder Phase Flatness | ~85ms / clip | Short-Time Fourier Transform |

*Inference tests conducted on standard x86 CPU architectures without dedicated GPU acceleration, demonstrating lightweight edge-viability.*

---

## 💻 Architecture & Tech Stack

* **Core Math & Signal Processing:** `NumPy`, `SciPy`, `OpenCV`, `Librosa`
* **API Gateway:** `FastAPI`
* **Testing & Integrity:** Custom `pytest` suite for asserting FFT magnitude and rPPG variance logic.
* **Visualization:** `React` (Lightweight client dashboard)

## 🚦 Automated CI/CD
The core engine is rigorously audited on every commit. The automated CI/CD pipeline runs a 5-stage parallel matrix including **Rust-based linting (Ruff)**, **Static Typing (MyPy)**, **Security Vulnerability Scanning (Bandit)**, and **Mathematical Unit Testing (Pytest)**.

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

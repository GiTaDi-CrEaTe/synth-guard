# 🛰️ SYNTH-GUARD // Deepfake Forensic Engine
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python)
![React](https://img.shields.io/badge/React-20232A?style=flat&logo=react)

**SYNTH-GUARD** is a high-performance multimedia OSINT tool designed to detect synthetic media and AI-generated deepfakes. It bypasses standard visual checks and targets the physical and mathematical inconsistencies that generative AI models leave behind.

---

## 🛠️ The Forensic Matrix

The engine runs a multi-layered heuristic analysis:
1. **Biological (rPPG):** Analyzes pixel variance to detect human heartbeats. Synthetic faces lack temporally coherent pulse signals.
2. **Structural (DCT):** Applies a 2D Discrete Cosine Transform to identify "checkerboard" artifacts in the high-frequency domain left by AI upsampling.
3. **Spectral (Acoustic):** Detects vocoder flatness and voice-cloning signatures using Librosa.
4. **Metadata:** Scrapes file headers for software fingerprints (Adobe, DeepFaceLab, etc.) and timestamp anomalies.

---

## 🚀 Local Deployment

### 1. Boot the Forensic Core (Backend)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
pip install -r requirements.txt
python main.py

2. Boot the Visual Terminal (Frontend)
Bash

cd frontend
npm install
npm run dev

Developed by Adi as part of a high-end OSINT research initiative.

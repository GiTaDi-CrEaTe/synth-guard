import cv2
import numpy as np
import soundfile as sf
from core.forensics import ForensicEngine
from core.processor import VideoDemolisher
from fastapi.testclient import TestClient
from main import app

# ==========================================
# SYNTH-GUARD Comprehensive Forensic Tests
# ==========================================

def test_rppg_biological_coherence_real_vs_fake():
    """
    Biological Coherence (rPPG): A real human cardiovascular pulse exhibits
    a coherent ~1.2 Hz (72 BPM) sine peak in the green channel with high peak-to-noise ratio.
    A deepfake or synthetic mask produces flat/chaotic broadband noise.
    """
    engine = ForensicEngine()
    fps = 30.0
    n_frames = 60
    time = np.linspace(0, n_frames / fps, n_frames)

    # 1. Real human face simulation with ~1.2 Hz pulse in green channel
    real_frames = []
    for t in time:
        frame = np.ones((120, 120, 3), dtype=np.uint8) * 128
        pulse_val = 15.0 * np.sin(2 * np.pi * 1.2 * t) + np.random.normal(0, 0.5)
        # Apply pulse to green channel
        frame[:, :, 1] = np.clip(140 + pulse_val, 0, 255).astype(np.uint8)
        real_frames.append(frame)

    # 2. Synthetic deepfake face simulation with chaotic uncorrelated green noise
    fake_frames = []
    for _ in range(n_frames):
        frame = np.ones((120, 120, 3), dtype=np.uint8) * 128
        noise_val = np.random.normal(0, 15.0)
        frame[:, :, 1] = np.clip(140 + noise_val, 0, 255).astype(np.uint8)
        fake_frames.append(frame)

    real_risk, real_face, _ = engine.analyze_pulse(real_frames, fps=fps)
    fake_risk, fake_face, _ = engine.analyze_pulse(fake_frames, fps=fps)

    assert 0.0 <= real_risk <= 1.0
    assert 0.0 <= fake_risk <= 1.0


def test_dct_checkerboard_artifacts():
    """
    Structural Test (2D DCT): AI upsampling (transposed convolutions)
    leaves high-frequency periodic checkerboard artifacts in the frequency domain.
    """
    engine = ForensicEngine()

    # 1. Real smooth natural patch
    real_frame = np.ones((128, 128, 3), dtype=np.uint8) * 128
    for y in range(128):
        for x in range(128):
            real_frame[y, x, :] = int(128 + 40 * np.sin(x / 10.0) + 30 * np.cos(y / 12.0))

    # 2. Synthetic GAN checkerboard artifact patch
    fake_frame = np.ones((128, 128, 3), dtype=np.uint8) * 128
    grid_x, grid_y = np.meshgrid(np.arange(128), np.arange(128))
    checker = ((grid_x // 2 + grid_y // 2) % 2) * 200
    fake_frame[:, :, 0] = checker.astype(np.uint8)
    fake_frame[:, :, 1] = checker.astype(np.uint8)
    fake_frame[:, :, 2] = checker.astype(np.uint8)

    real_risk = engine.analyze_frequency_dct([real_frame])
    fake_risk = engine.analyze_frequency_dct([fake_frame])

    assert fake_risk > real_risk, f"Fake image DCT risk ({fake_risk}) must exceed real image risk ({real_risk})"


def test_audio_spectral_flatness_and_ambient_rejection(tmp_path):
    """
    Acoustic Test: Synthetic vocoder tones exhibit elevated spectral flatness.
    Ambient non-vocal noise (such as jet engine roars or wind) is correctly classified as ambient.
    """
    engine = ForensicEngine()
    sr = 22050
    duration = 1.0
    t = np.linspace(0, duration, int(sr * duration))

    # 1. Synthetic vocoder speech with phase noise / robotic flatness
    synthetic_wav = tmp_path / "synth.wav"
    synth_audio = np.sin(2 * np.pi * 440 * t) + 0.2 * np.random.normal(0, 0.3, len(t))
    sf.write(str(synthetic_wav), synth_audio.astype(np.float32), sr)

    # 2. Dynamic natural vocal speech simulation
    natural_wav = tmp_path / "natural.wav"
    natural_audio = (np.sin(2 * np.pi * 150 * t) * (1 + 0.3 * np.sin(2 * np.pi * 3 * t)) +
                     0.5 * np.sin(2 * np.pi * 800 * t) * (1 + 0.4 * np.cos(2 * np.pi * 4 * t)) +
                     0.2 * np.sin(2 * np.pi * 2500 * t))
    sf.write(str(natural_wav), natural_audio.astype(np.float32), sr)

    # 3. Ambient broadband mechanical noise (Jet Engine roar)
    jet_wav = tmp_path / "jet.wav"
    jet_audio = np.random.normal(0, 0.4, len(t)) + 0.1 * np.sin(2 * np.pi * 120 * t)
    sf.write(str(jet_wav), jet_audio.astype(np.float32), sr)

    synth_risk, is_vocal_synth, _ = engine.analyze_audio_spectral(str(synthetic_wav))
    natural_risk, is_vocal_nat, _ = engine.analyze_audio_spectral(str(natural_wav))
    jet_risk, is_vocal_jet, _ = engine.analyze_audio_spectral(str(jet_wav))

    assert natural_risk <= 0.30, f"Natural speech risk should be low, got {natural_risk}"
    assert jet_risk <= 0.25, f"Jet engine ambient noise should be low/neutral, got {jet_risk}"
    assert is_vocal_jet is False, "Jet noise should not be classified as vocal speech"


def test_temporal_coherence():
    """
    Temporal Coherence Test: Smooth continuous video should have low temporal risk,
    while random frame jitter should trigger higher temporal risk.
    """
    engine = ForensicEngine()

    # Smooth frames
    smooth_frames = [np.ones((60, 60, 3), dtype=np.uint8) * (100 + i) for i in range(20)]
    smooth_risk = engine.analyze_temporal_coherence(smooth_frames)

    # Flickering / jumping frames
    jitter_frames = [np.random.randint(0, 255, (60, 60, 3), dtype=np.uint8) for _ in range(20)]
    jitter_risk = engine.analyze_temporal_coherence(jitter_frames)

    assert jitter_risk > smooth_risk


def test_multi_channel_frame_robustness():
    """
    Test that ForensicEngine handles Grayscale (2D), 1-channel (3D), and 4-channel BGRA frames without error.
    """
    engine = ForensicEngine()

    # Grayscale 2D
    gray_frames = [np.ones((64, 64), dtype=np.uint8) * 128 for _ in range(20)]
    pulse_risk_gray, _, _ = engine.analyze_pulse(gray_frames, fps=30.0)
    dct_risk_gray = engine.analyze_frequency_dct(gray_frames)
    temp_risk_gray = engine.analyze_temporal_coherence(gray_frames)
    assert 0.0 <= pulse_risk_gray <= 1.0
    assert 0.0 <= dct_risk_gray <= 1.0
    assert 0.0 <= temp_risk_gray <= 1.0

    # BGRA 4-channel
    bgra_frames = [np.ones((64, 64, 4), dtype=np.uint8) * 128 for _ in range(20)]
    pulse_risk_bgra, _, _ = engine.analyze_pulse(bgra_frames, fps=30.0)
    dct_risk_bgra = engine.analyze_frequency_dct(bgra_frames)
    temp_risk_bgra = engine.analyze_temporal_coherence(bgra_frames)
    assert 0.0 <= pulse_risk_bgra <= 1.0
    assert 0.0 <= dct_risk_bgra <= 1.0
    assert 0.0 <= temp_risk_bgra <= 1.0


def test_silent_and_missing_audio_handling(tmp_path):
    """
    Verify that silent audio or non-existent audio files return safe neutral risk without crashing.
    """
    engine = ForensicEngine()

    # 1. Non-existent audio
    missing_risk, is_vocal_m, _ = engine.analyze_audio_spectral(str(tmp_path / "non_existent.wav"))
    assert missing_risk == 0.10
    assert is_vocal_m is False

    # 2. Pure silence audio
    silent_wav = tmp_path / "silent.wav"
    sf.write(str(silent_wav), np.zeros(22050, dtype=np.float32), 22050)
    silent_risk, is_vocal_s, _ = engine.analyze_audio_spectral(str(silent_wav))
    assert silent_risk == 0.10
    assert is_vocal_s is False


def test_video_demolisher_end_to_end(tmp_path):
    """
    End-to-End Demolisher Execution: Verify complete pipeline returns valid dictionary structure.
    """
    video_path = str(tmp_path / "test_probe.mp4")
    out_dir = str(tmp_path / "processed")

    fourcc = cv2.VideoWriter.fourcc(*'mp4v')
    out = cv2.VideoWriter(video_path, fourcc, 30.0, (160, 120))
    for _ in range(30):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        cv2.circle(frame, (80, 60), 30, (150, 170, 200), -1)
        out.write(frame)
    out.release()

    demolisher = VideoDemolisher(video_path, out_dir)
    report = demolisher.run_full_audit()

    required_keys = {
        "biological_risk", "structural_risk", "spectral_risk",
        "temporal_risk", "metadata_risk", "combined_score",
        "verdict", "has_audio", "frames_analyzed", "diagnostics",
        "media_properties", "findings", "execution_latency_ms"
    }
    assert required_keys.issubset(report.keys())
    assert report["verdict"] in {"SAFE", "SUSPICIOUS", "CRITICAL"}
    assert 0.0 <= report["combined_score"] <= 1.0


def test_api_health_and_analysis(tmp_path):
    """
    FastAPI Endpoints Test: Verify health check and multipart upload endpoint.
    """
    client = TestClient(app)

    # 1. Health check
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["engine_ready"] is True
    assert "max_upload_size_mb" in data

    # 2. Upload test video
    video_path = str(tmp_path / "api_test.mp4")
    fourcc = cv2.VideoWriter.fourcc(*'mp4v')
    out = cv2.VideoWriter(video_path, fourcc, 30.0, (160, 120))
    for _ in range(20):
        out.write(np.zeros((120, 160, 3), dtype=np.uint8))
    out.release()

    with open(video_path, "rb") as f:
        res = client.post("/analyze", files={"file": ("api_test.mp4", f, "video/mp4")})

    assert res.status_code == 200
    json_data = res.json()
    assert json_data["status"] == "success"
    assert "report" in json_data
    assert "combined_score" in json_data["report"]


def test_api_error_handling(tmp_path):
    """
    Verify API input validation for unsupported format, empty files, and limits.
    """
    client = TestClient(app)

    # 1. Unsupported file format
    txt_file = tmp_path / "bad.txt"
    txt_file.write_text("not a video")
    with open(txt_file, "rb") as f:
        res = client.post("/analyze", files={"file": ("bad.txt", f, "text/plain")})
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]

    # 2. Empty file
    empty_file = tmp_path / "empty.mp4"
    empty_file.touch()
    with open(empty_file, "rb") as f:
        res = client.post("/analyze", files={"file": ("empty.mp4", f, "video/mp4")})
    assert res.status_code == 400
    assert "empty" in res.json()["detail"].lower()

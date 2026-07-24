import numpy as np
import pytest

# ==========================================
# SYNTH-GUARD Mathematical Heuristics Tests
# ==========================================

def test_rppg_biological_coherence():
    """
    Biological Test (rPPG): A real human face exhibits a coherent heartbeat pulse 
    in the green channel. A deepfake lacks this temporal coherence.
    """
    # 1. Simulate a real human pulse (clean sine wave + minor noise)
    time = np.linspace(0, 10, 100)
    real_pulse = np.sin(time) + np.random.normal(0, 0.1, 100)
    
    # 2. Simulate a deepfake pulse (temporally incoherent noise)
    fake_pulse = np.random.normal(0, 1.0, 100)

    # 3. The variance/entropy of a deepfake signal should be mathematically higher
    real_variance = np.var(real_pulse)
    fake_variance = np.var(fake_pulse)
    
    assert real_variance < fake_variance, "Deepfake rPPG variance must exceed real biological pulse variance."

def test_dct_checkerboard_artifacts():
    """
    Structural Test (DCT): AI upsampling (e.g., transposed convolutions in GANs) 
    leaves high-frequency checkerboard artifacts in the frequency domain.
    """
    # 1. Simulate a real image (smooth gradient, low high-frequency noise)
    real_image = np.ones((64, 64)) * 128
    
    # 2. Simulate an AI generated image (checkerboard artifact pattern)
    fake_image = (np.indices((64, 64)).sum(axis=0) % 2) * 255

    # 3. Calculate 2D Fast Fourier Transform to find high-frequency magnitude
    fake_fft = np.fft.fftshift(np.fft.fft2(fake_image))
    fake_magnitude = np.mean(20 * np.log(np.abs(fake_fft) + 1))
    
    real_fft = np.fft.fftshift(np.fft.fft2(real_image))
    real_magnitude = np.mean(20 * np.log(np.abs(real_fft) + 1))

    # 4. The fake image must trigger a higher frequency magnitude spike
    assert fake_magnitude > real_magnitude, "AI structural artifacts must produce higher frequency magnitudes than real images."

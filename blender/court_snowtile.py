"""A repeating picture of packed snow: gentle wind ripples and fine grain, as normals, with a breath of blue in the hollows."""
import math
import os
import sys

import numpy as np
from scipy import fft as sfft

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def band(rng, n, lo, hi, stretch=1.0, turn=0.0):
    """Repeating noise whose waves are lo..hi to the picture."""
    fy, fx = np.meshgrid(sfft.fftfreq(n) * n, sfft.rfftfreq(n) * n, indexing="ij")
    c, s = math.cos(turn), math.sin(turn)
    f = np.hypot((fx * c + fy * s), (-fx * s + fy * c) * stretch)
    g = np.exp(-(np.log(np.maximum(f, 1e-6) / math.sqrt(lo * hi)) / math.log(hi / lo) * 1.6) ** 2)
    a = sfft.irfft2(sfft.rfft2(rng.normal(size=(n, n))) * g, s=(n, n))
    return a / a.std()


def tile(n=512, seed=3):
    rng = np.random.default_rng(seed)
    H = 2.6 * band(rng, n, 2, 5) + 1.25 * band(rng, n, 6, 13, 2.2, 0.35) + 0.42 * band(rng, n, 18, 40, 1.4, 0.35) + 0.16 * band(rng, n, 70, 150)
    gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2
    N = np.stack([-gx, gy, np.full_like(H, 1.0)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    h = np.clip((H - H.mean()) / (H.std() * 3), -1, 1)
    c = np.array([243, 245, 251]) / 255 * (0.975 + 0.025 * h)[..., None] + np.array([-0.010, -0.002, 0.006]) * (h < 0)[..., None] * -h[..., None]
    return np.clip(c, 0, 1), N * 0.5 + 0.5

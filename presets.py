# presets.py

# Built-in sound signatures.
# We use 'p' for the continuous, click-free phase array.
# 'p_mod' provides an integrated modulation phase to keep FM/Complex synthesis perfectly smooth.
DEFAULT_PRESETS = {
    "Cosmic Sine (Smooth)": "np.sin(p)",
    "Retro Chiptune (Square)": "np.sign(np.sin(p))",
    "Neon Sawtune (Aggressive)": "np.arctan(np.tan(p / 2))",
    "Alien FM (Modulated)": "np.sin(p + np.sin(p_mod) * 4)",
    "Deep Cyber Drone": "np.sin(p) * np.cos(p_mod * 0.25)"
}
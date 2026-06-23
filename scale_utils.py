# scale_utils.py
import numpy as np

# Standard frequencies mapping for common musical scales (Rooted in A=440Hz base)
SCALES = {
    "Chromatic (All Notes)": None,  # Bypass quantization
    "Minor Pentatonic (Space/Moody)": [0, 3, 5, 7, 10],
    "Major Pentatonic (Bright/Epic)": [0, 2, 4, 7, 9],
    "Phrygian (Mysterious/Alien)": [0, 1, 3, 5, 7, 8, 10],
    "Aeolian Natural Minor": [0, 2, 3, 5, 7, 8, 10]
}


def snap_frequency_to_scale(raw_freq, scale_name):
    """Snaps an arbitrary frequency to the closest note in a given musical scale."""
    intervals = SCALES.get(scale_name)
    if intervals is None:
        return raw_freq  # Chromatic bypass

    # Base reference frequency: A4 = 440Hz
    base_freq = 440.0

    # Calculate how many semitones away the raw frequency is from our base note
    raw_semitones = 12 * np.log2(raw_freq / base_freq)

    # Determine the target octave and local note position within that octave
    octave = np.floor(raw_semitones / 12)
    note_in_octave = raw_semitones % 12

    # Find the closest matching note step available in our selected musical scale scale
    closest_interval = min(intervals, key=lambda x: abs(x - note_in_octave))

    # Reconstruct the perfect, quantized frequency value
    quantized_semitones = (octave * 12) + closest_interval
    quantized_freq = base_freq * (2 ** (quantized_semitones / 12.0))

    return float(quantized_freq)
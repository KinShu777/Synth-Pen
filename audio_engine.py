import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0
        self.volume = 0.0
        self.panning = 0.0
        self.stream = None

        # Track 4 distinct phase accumulators for our 4 chord notes
        self.phase_1 = 0.0
        self.phase_2 = 0.0
        self.phase_3 = 0.0
        self.phase_4 = 0.0

        self.formula = "np.sin(t)"
        self.osc_count = 4  # Running 4 voices for a full chord stack

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates a rich multi-note orchestral chord cluster instantly."""

        # Define the exact mathematical multipliers for a cinematic Minor 7th chord
        f1 = self.frequency  # Root Note
        f2 = self.frequency * 1.1892  # Minor 3rd (Emotional layer)
        f3 = self.frequency * 1.4983  # Perfect 5th (Power layer)
        f4 = self.frequency * 1.7818  # Minor 7th (Deep space/Starry layer)

        # OSC 1: Root
        step1 = 2 * np.pi * f1 / self.sample_rate
        arr1 = self.phase_1 + np.arange(frames) * step1
        self.phase_1 = (self.phase_1 + frames * step1) % (2 * np.pi)
        w1 = eval(self.formula, {"__builtins__": None}, {'t': arr1, 'f': f1, 'np': np})

        combined_signal = w1 * 0.30

        # OSC 2: Minor 3rd
        if self.osc_count >= 2:
            step2 = 2 * np.pi * f2 / self.sample_rate
            arr2 = self.phase_2 + np.arange(frames) * step2
            self.phase_2 = (self.phase_2 + frames * step2) % (2 * np.pi)
            w2 = eval(self.formula, {"__builtins__": None}, {'t': arr2, 'f': f2, 'np': np})
            combined_signal += w2 * 0.25

        # OSC 3: Perfect 5th
        if self.osc_count >= 3:
            step3 = 2 * np.pi * f3 / self.sample_rate
            arr3 = self.phase_3 + np.arange(frames) * step3
            self.phase_3 = (self.phase_3 + frames * step3) % (2 * np.pi)
            w3 = eval(self.formula, {"__builtins__": None}, {'t': arr3, 'f': f3, 'np': np})
            combined_signal += w3 * 0.25

        # OSC 4: Space Minor 7th
        if self.osc_count == 4:
            step4 = 2 * np.pi * f4 / self.sample_rate
            arr4 = self.phase_4 + np.arange(frames) * step4
            self.phase_4 = (self.phase_4 + frames * step4) % (2 * np.pi)
            w4 = eval(self.formula, {"__builtins__": None}, {'t': arr4, 'f': f4, 'np': np})
            combined_signal += w4 * 0.20

        try:
            audio_signal = np.clip(combined_signal, -1.0, 1.0)
        except Exception:
            audio_signal = np.zeros(frames)

        left_gain = 0.5 * (1.0 - self.panning)
        right_gain = 0.5 * (1.0 + self.panning)

        outdata[:, 0] = audio_signal * self.volume * left_gain
        outdata[:, 1] = audio_signal * self.volume * right_gain

    def start(self):
        self.stream = sd.OutputStream(channels=2, callback=self._audio_callback, samplerate=self.sample_rate)
        self.stream.start()

    def stop(self):
        if self.stream:
            self.stream.stop();
            self.stream.close()

    def set_volume(self, value: float):
        self.volume = max(0.0, min(value, 1.0))

    def set_frequency(self, value: float):
        self.frequency = max(80.0, min(value, 1000.0))  # Slightly lowered max to keep chords pleasant

    def set_panning(self, value: float):
        self.panning = max(-1.0, min(value, 1.0))

    def set_formula(self, formula_str: str):
        self.formula = formula_str if formula_str.strip() else "np.sin(t)"

    def set_osc_count(self, count: int):
        self.osc_count = max(1, min(count, 4))
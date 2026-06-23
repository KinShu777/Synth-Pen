import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0
        self.volume = 0.0  # Managed dynamically by pen pressure or master slider
        self.master_gain = 0.8  # Default master gain slider value
        self.panning = 0.0
        self.stream = None

        # Continuous phase accumulators for up to 4 chords
        self.phases = [0.0, 0.0, 0.0, 0.0]
        # Dedicated modulation phase accumulators to kill FM synthesis crackles
        self.phases_mod = [0.0, 0.0, 0.0, 0.0]

        self.formula = "np.sin(p)"
        self.osc_count = 4

    def _audio_callback(self, outdata, frames, time_info, status):
        # Calculate frequency steps for a Minor 7th chord layout
        freqs = [
            self.frequency,
            self.frequency * 1.1892,
            self.frequency * 1.4983,
            self.frequency * 1.7818
        ]

        combined_signal = np.zeros(frames)
        active_cores = self.osc_count

        # Core weights to distribute amplitude cleanly
        weights = [0.35, 0.25, 0.22, 0.18]

        for i in range(active_cores):
            f = freqs[i]

            # 1. Base phase step calculation
            step = 2 * np.pi * f / self.sample_rate
            arr_p = self.phases[i] + np.arange(frames) * step
            self.phases[i] = (self.phases[i] + frames * step) % (2 * np.pi)

            # 2. Modulation phase step calculation (scaled for FM presets)
            step_mod = 2 * np.pi * (f * 1.5) / self.sample_rate
            arr_p_mod = self.phases_mod[i] + np.arange(frames) * step_mod
            self.phases_mod[i] = (self.phases_mod[i] + frames * step_mod) % (2 * np.pi)

            context = {'p': arr_p, 'p_mod': arr_p_mod, 'f': f, 'np': np}
            try:
                wave = eval(self.formula, {"__builtins__": None}, context)
                combined_signal += wave * weights[i]
            except Exception:
                pass

        audio_signal = np.clip(combined_signal, -1.0, 1.0)

        left_gain = 0.5 * (1.0 - self.panning)
        right_gain = 0.5 * (1.0 + self.panning)

        # Apply volume (pressure) combined with the Master Gain Slider multiplier
        total_volume = self.volume * self.master_gain
        outdata[:, 0] = audio_signal * total_volume * left_gain
        outdata[:, 1] = audio_signal * total_volume * right_gain

    def start(self):
        self.stream = sd.OutputStream(channels=2, callback=self._audio_callback, samplerate=self.sample_rate)
        self.stream.start()

    def stop(self):
        if self.stream: self.stream.stop(); self.stream.close()

    def set_volume(self, value: float):
        self.volume = max(0.0, min(value, 1.0))

    def set_master_gain(self, value: float):
        self.master_gain = max(0.0, min(value, 1.0))

    def set_frequency(self, value: float):
        self.frequency = max(80.0, min(value, 1000.0))

    def set_panning(self, value: float):
        self.panning = max(-1.0, min(value, 1.0))

    def set_formula(self, formula_str: str):
        self.formula = formula_str if formula_str.strip() else "np.sin(p)"

    def set_osc_count(self, count: int):
        self.osc_count = max(1, min(count, 4))
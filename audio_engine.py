import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0
        self.volume = 0.0
        self.panning = 0.0
        self.stream = None
        self.phase = 0.0

        # Default starting formula (Standard smooth Sine Wave)
        self.formula = "np.sin(t)"

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates audio samples by executing a user-defined math string."""
        phase_step = 2 * np.pi * self.frequency / self.sample_rate
        phase_array = self.phase + np.arange(frames) * phase_step
        self.phase = (self.phase + frames * phase_step) % (2 * np.pi)

        # Provide the variable context definitions for the user formula evaluation
        context = {
            't': phase_array,
            'f': self.frequency,
            'np': np
        }

        try:
            # Safely process the user's string math equation
            custom_wave = eval(self.formula, {"__builtins__": None}, context)

            # Ensure the output format matches a proper numpy array scale
            if isinstance(custom_wave, (int, float)):
                custom_wave = np.full(frames, custom_wave)

            # Quick clip guard to prevent blowing out speakers if the equation is huge
            audio_signal = np.clip(custom_wave, -1.0, 1.0)

        except Exception:
            # Fallback to silence if the user types a broken/incomplete equation
            audio_signal = np.zeros(frames)

        # Apply volume and panning mix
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
        self.frequency = max(80.0, min(value, 2000.0))

    def set_panning(self, value: float):
        self.panning = max(-1.0, min(value, 1.0))

    def set_formula(self, formula_str: str):
        """Updates the live sound production formula safely."""
        self.formula = formula_str if formula_str.strip() else "np.sin(t)"
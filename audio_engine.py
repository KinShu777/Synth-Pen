# audio_engine.py
import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.master_gain = 0.8
        self.stream = None
        self.formula = "np.sin(p)"

        # --- PEN MODULE CHANNELS ---
        self.osc_count = 4
        self.chord_multipliers = [1.0, 1.1892, 1.4983, 1.7818]
        self.pen_frequency = 440.0
        self.pen_volume = 0.0
        self.pen_panning = 0.0
        self.pen_gate = False
        self.pen_envelope = 0.0
        self.pen_phases = [0.0, 0.0, 0.0, 0.0]
        self.pen_phases_mod = [0.0, 0.0, 0.0, 0.0]

        # --- KEYBOARD MODULE CHANNELS (Decoupled for Independent Polyphony) ---
        self.kb_osc_count = 1
        self.kb_chord_multipliers = [1.0, 1.0, 1.0, 1.0]
        self.kb_frequency = 261.63
        self.kb_panning = 0.0
        self.kb_gate = False
        self.kb_envelope = 0.0
        self.kb_phases = [0.0, 0.0, 0.0, 0.0]
        self.kb_phases_mod = [0.0, 0.0, 0.0, 0.0]

        self.attack_time = 0.05
        self.release_time = 0.40

    def _audio_callback(self, outdata, frames, time_info, status):
        combined_signal = np.zeros(frames)
        weights = [0.35, 0.25, 0.22, 0.18]
        attack_step = 1.0 / (self.attack_time * self.sample_rate)
        release_step = 1.0 / (self.release_time * self.sample_rate)

        # 1. GENERATE ACTIVE PEN VOICE LAYERS
        pen_signal = np.zeros(frames)
        pen_env_array = np.zeros(frames)
        for f_idx in range(frames):
            if self.pen_gate:
                self.pen_envelope = min(1.0, self.pen_envelope + attack_step)
            else:
                self.pen_envelope = max(0.0, self.pen_envelope - release_step)
            pen_env_array[f_idx] = self.pen_envelope

        if self.pen_envelope > 0.001:
            pen_freqs = [self.pen_frequency * m for m in self.chord_multipliers]
            for i in range(self.osc_count):
                f = pen_freqs[i]
                step = 2 * np.pi * f / self.sample_rate
                arr_p = self.pen_phases[i] + np.arange(frames) * step
                self.pen_phases[i] = (self.pen_phases[i] + frames * step) % (2 * np.pi)

                step_mod = 2 * np.pi * (f * 1.5) / self.sample_rate
                arr_p_mod = self.pen_phases_mod[i] + np.arange(frames) * step_mod
                self.pen_phases_mod[i] = (self.pen_phases_mod[i] + frames * step_mod) % (2 * np.pi)

                context = {'p': arr_p, 'p_mod': arr_p_mod, 'f': f, 'np': np}
                try:
                    pen_signal += eval(self.formula, {"__builtins__": None}, context) * weights[i]
                except Exception:
                    pass
            pen_signal = np.clip(pen_signal, -1.0, 1.0) * (pen_env_array * self.pen_volume * self.master_gain)

        # 2. GENERATE POLYPHONIC KEYBOARD VOICE LAYERS
        kb_signal = np.zeros(frames)
        kb_env_array = np.zeros(frames)
        for f_idx in range(frames):
            if self.kb_gate:
                self.kb_envelope = min(1.0, self.kb_envelope + attack_step)
            else:
                self.kb_envelope = max(0.0, self.kb_envelope - release_step)
            kb_env_array[f_idx] = self.kb_envelope

        if self.kb_envelope > 0.001:
            kb_freqs = [self.kb_frequency * m for m in self.kb_chord_multipliers]
            for i in range(self.kb_osc_count):
                f = kb_freqs[i]
                step = 2 * np.pi * f / self.sample_rate
                arr_p = self.kb_phases[i] + np.arange(frames) * step
                self.kb_phases[i] = (self.kb_phases[i] + frames * step) % (2 * np.pi)

                context = {'p': arr_p, 'p_mod': arr_p * 1.5, 'f': f, 'np': np}
                try:
                    kb_signal += eval(self.formula, {"__builtins__": None}, context) * weights[i]
                except Exception:
                    pass
            kb_signal = np.clip(kb_signal, -1.0, 1.0) * (kb_env_array * 0.70 * self.master_gain)

        # --- LINEAR PAN LAW FOR TRUE SPEAKER COMPATIBILITY ---
        left_pan_gain = 0.5 * (1.0 - self.pen_panning)
        right_pan_gain = 0.5 * (1.0 + self.pen_panning)

        kb_left_gain = 0.5 * (1.0 - self.kb_panning)
        kb_right_gain = 0.5 * (1.0 + self.kb_panning)

        # Build final mixed output channels
        outdata[:, 0] = (pen_signal * left_pan_gain) + (kb_signal * kb_left_gain)
        outdata[:, 1] = (pen_signal * right_pan_gain) + (kb_signal * kb_right_gain)

    def start(self):
        self.stream = sd.OutputStream(channels=2, callback=self._audio_callback, samplerate=self.sample_rate)
        self.stream.start()

    def stop(self):
        if self.stream: self.stream.stop(); self.stream.close()

    def set_master_gain(self, value: float):
        self.master_gain = max(0.0, min(value, 1.0))

    def set_formula(self, formula_str: str):
        self.formula = formula_str if formula_str.strip() else "np.sin(p)"

    def set_osc_count(self, count: int):
        self.osc_count = max(1, min(count, 4))

    def set_envelope_times(self, attack: float, release: float):
        self.attack_time = max(0.01, attack)
        self.release_time = max(0.01, release)
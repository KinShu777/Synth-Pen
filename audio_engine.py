import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0
        self.volume = 0.0
        self.panning = 0.0
        self.stream = None

        # FIX: Track the continuous angular phase instead of raw time steps
        self.phase = 0.0

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates continuous click-free audio by accumulating phase dynamically."""
        # 1. Calculate how much phase angle changes per sample at the current frequency
        # Delta Phase = 2 * PI * Freq / Sample_Rate
        phase_step = 2 * np.pi * self.frequency / self.sample_rate

        # 2. Build a continuous array of phase angles for this block of frames
        phase_array = self.phase + np.arange(frames) * phase_step

        # 3. Save the final ending phase step so the next audio block starts exactly where this one left off
        self.phase = (self.phase + frames * phase_step) % (2 * np.pi)

        # 4. Compute the smooth glitch-free wave
        sine_wave = np.sin(phase_array)

        # Linear stereo panning calculation
        left_gain = 0.5 * (1.0 - self.panning)
        right_gain = 0.5 * (1.0 + self.panning)

        # Apply gains to speaker channels
        outdata[:, 0] = sine_wave * self.volume * left_gain
        outdata[:, 1] = sine_wave * self.volume * right_gain

    def start(self):
        self.stream = sd.OutputStream(
            channels=2,
            callback=self._audio_callback,
            samplerate=self.sample_rate
        )
        self.stream.start()

    def stop(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()

    def set_volume(self, value: float):
        self.volume = max(0.0, min(value, 1.0))

    def set_frequency(self, value: float):
        self.frequency = max(80.0, min(value, 2000.0))

    def set_panning(self, value: float):
        self.panning = max(-1.0, min(value, 1.0))
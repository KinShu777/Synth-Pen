import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0
        self.volume = 0.0
        self.panning = 0.0  # -1.0 (Left) to +1.0 (Right)
        self.phase = 0.0
        self.stream = None

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates continuous audio samples with live volume, frequency, and stereo panning."""
        t = (self.phase + np.arange(frames)) / self.sample_rate
        self.phase += frames

        # Base audio wave
        sine_wave = np.sin(2 * np.pi * self.frequency * t)

        # Calculate linear panning multipliers for left and right channels
        # If panning is 0.0 (center) -> both are 0.5
        # If panning is -1.0 (left)  -> left is 1.0, right is 0.0
        left_gain = 0.5 * (1.0 - self.panning)
        right_gain = 0.5 * (1.0 + self.panning)

        # Apply volume *and* channel-specific panning multiplier
        outdata[:, 0] = sine_wave * self.volume * left_gain  # Left Channel
        outdata[:, 1] = sine_wave * self.volume * right_gain  # Right Channel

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
        """Setter to update audio pan position dynamically (-1.0 to 1.0)."""
        self.panning = max(-1.0, min(value, 1.0))
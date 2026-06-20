import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.frequency = 440.0  # Live frequency updated by tablet
        self.volume = 0.0  # Live volume updated by tablet
        self.phase = 0.0
        self.stream = None

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates continuous audio samples using the live volume and frequency."""
        # Calculate time step array dynamically based on the current phase tracker
        t = (self.phase + np.arange(frames)) / self.sample_rate
        self.phase += frames

        # Generate wave with live frequency and volume
        sine_wave = np.sin(2 * np.pi * self.frequency * t)
        audio_signal = sine_wave * self.volume

        outdata[:, 0] = audio_signal  # Left
        outdata[:, 1] = audio_signal  # Right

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
        """Setter to update the synth pitch dynamically (e.g., 100Hz to 2000Hz)."""
        # Keep the frequency within safe, audible, and pleasant hearing ranges
        self.frequency = max(80.0, min(value, 2000.0))
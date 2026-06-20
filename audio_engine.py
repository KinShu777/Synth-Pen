import numpy as np
import sounddevice as sd


class AudioSynth:
    def __init__(self, frequency=440.0, sample_rate=44100):
        self.frequency = frequency
        self.sample_rate = sample_rate
        self.volume = 0.0  # Controlled dynamically by the tablet
        self.phase = 0.0
        self.stream = None

    def _audio_callback(self, outdata, frames, time_info, status):
        """Generates continuous audio samples using the current live volume."""
        t = (self.phase + np.arange(frames)) / self.sample_rate
        self.phase += frames

        # Generate the wave and scale by the live volume attribute
        sine_wave = np.sin(2 * np.pi * self.frequency * t)
        audio_signal = sine_wave * self.volume

        outdata[:, 0] = audio_signal  # Left Speaker
        outdata[:, 1] = audio_signal  # Right Speaker

    def start(self):
        """Starts the background audio stream."""
        self.stream = sd.OutputStream(
            channels=2,
            callback=self._audio_callback,
            samplerate=self.sample_rate
        )
        self.stream.start()

    def stop(self):
        """Closes the audio stream safely."""
        if self.stream:
            self.stream.stop()
            self.stream.close()

    def set_volume(self, value: float):
        """Setter to update the synth volume from external modules (0.0 to 1.0)."""
        self.volume = max(0.0, min(value, 1.0))
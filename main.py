import sys
from PySide6.QtWidgets import QApplication
from audio_engine import AudioSynth
from tablet_engine import PenAudioSynthWindow


def main():
    app = QApplication(sys.argv)

    synth = AudioSynth()
    synth.start()

    window = PenAudioSynthWindow(audio_engine=synth)
    window.show()

    exit_code = app.exec()
    synth.stop()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
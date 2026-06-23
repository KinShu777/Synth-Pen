# 🎛️ Synth Pen Workspace Panel

An advanced, high-performance modular hybrid software synthesizer designed for zero-latency musical performance. **Synth Pen** bridges the gap between hardware and software by allowing artists to use their **graphics tablet stylus pen vectors** (Pressure, X, and Y positions) as continuous fluid modulation streams, alongside a fully polyphonic, **piano-mapped computer keyboard engine**. If a graphics tablet is not connected, the app seamlessly falls back to a standard **mouse click-and-drag controller** at full simulated volume.

Developed natively in Python utilizing **PySide6 (Qt for Python)** for the multi-panel dark mode GUI layout interface, **Sounddevice** for direct low-overhead audio streaming buffers, and **NumPy** for vector-optimized mathematical oscillator calculations.

---

## 🚀 Key Feature Sets

* **Dual-Engine Simultaneous Synthesis:** Processes independent phase accumulator streams for both tablet/mouse drawing events and musical keyboard note queries side by side.
* **Continuous Surface Mapping Matrix:** * **Y-Axis:** Fluid pitch modulation (Scalable frequencies from 220Hz to 880Hz).
  * **X-Axis:** Stereo panning field allocation coefficients utilizing linear panning laws for true speaker safety.
  * **Stylus Tip Pressure / Mouse Click:** Scales continuous voice tracking variables coupled directly to ADSR rise steps (Mice simulate a constant 100% full-pressure volume).
* **True Keyboard Polyphony:** Implements sorted hardware note tracking queues via Python sets (`set()`), allowing users to play chords and polyphonic harmony lines smoothly without key stutter or preset interruption.
* **Dynamic Scale Quantization:** Includes an integrated music theory module to snap arbitrary continuous analog surface frequencies directly to target scale intervals (e.g., *Minor Pentatonic*, *Phrygian*, *Major Pentatonic*).
* **Live Mathematical Graphing:** Features a lightweight custom widget that plots a preview visualization of the active wave equation across a full cycle period ($0$ to $2\pi$).
* **Preset Persistence & Management:** Reads and writes instrument profiles dynamically to a localized `presets.json` file, featuring custom user preset deletion and a system audio panic rescue switch.
* **Speaker Phase Safety:** Fully structured output channels calculated via safe linear panning vectors, rendering audio crystal clear across both headphones and standard integrated laptop speaker hardware.

---

##  Computer Piano Keyboard Mapping Matrix

Your left hand acts as the pitch controller using a piano-style layout, while your right hand utilizes the graphics tablet pen (or mouse) for modulation, chord stacking, or frequency sliding:

```text
  Top Row (Black Accidentals):      [E]   [R]         [Y]   [U]   [I]
                                   [C#]  [D#]        [F#]  [G#]  [A#]
  Home Row (White Core Notes):   [S]   [D]   [F]   [G]   [H]   [J]   [K]   [L]
                                 [C]   [D]   [E]   [F]   [G]   [A]   [B]   [C]

  Octave Controls:    [A] -> Shift Octave Down   |   [;] -> Shift Octave Up

  System Prerequisites & Installation
Ensure you have a modern Python 3.10+ installation set up on your machine. Install the required external core packages via pip:

Bash
pip install numpy sounddevice PySide6
Application Structure Blueprint
Ensure your project directory matches this modular organization framework:

main.py — Application entry script initialization.

audio_engine.py — Low-latency math core and multi-channel audio callback routines.

tablet_engine.py — Master shell layout wrapper and key intercept handlers.

sidebar_widget.py — Control deck panels, envelope inputs, and files management buttons.

canvas_widget.py — Stylus/mouse coordinate tracker and background musical key visualization lines.

scale_utils.py — Mathematical frequency snap algorithms.

formula_graph_widget.py — Static mathematical graph drawing utility.

⚡ Quick-Start Guide
To run the workspace synth, execute the entry script inside your workspace folder:

Bash
python main.py
Select a preset from the Instrument Preset Selection menu (e.g., Warm Pillow Lofi or Liquid Laser Lead).

Set your musical scale preference via the Scale Lock drop-down box to watch the performance canvas light up valid note paths.

Left-click and drag your mouse (or hover/press your tablet stylus) over the dark canvas area to slide notes, and use your left hand to overlay chords across the home row keys!

Lemme know what features you would like to see.
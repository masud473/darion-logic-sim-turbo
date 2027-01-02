# Darion Logic Sim

Darion Logic Sim is a Python-based digital logic simulator featuring a PySide6 visual editor and a dual-backend simulation architecture built with Cython. It is designed to be highly interactive, visually stunning, and parallel to real-life simulation, allowing the user to practice Logic Design skills with ease of use.

![Darion Screenshot](assets/darion-decoder.png)

## Features

- Extremely fast circuit simulation using precompiled Cython backend.
- Exact for its delay model (load-dependent propagation delay, self-oscillation), with single-gate delays fitted to a cell library but whole paths not calibrated; see `research/Timing_Report.md`.
- Minimal but powerful and customizable user interface.
- Circuit building experience is made to be as smooth and unobtrusive as possible with QoL features.
- For wiring components, pin-to-pin approach is used instead of manual path-drawing for a smoother design experience. Created wires will path-find to maintain a clean layout without clutter.
- Simulation speed can be controlled to view and diagnose circuit propagation in great detail.
- Projects can be converted and reused as integrated circuits (IC) to build large complex systems.
- Runs locally without any need for an internet connection.
- Cross-platform compatibility.

---

## Build Instructions

**1. Create and activate a Python virtual environment:**

```bash
# Linux / macOS
python -m venv env
source env/bin/activate

# Windows
python -m venv env
env\Scripts\activate.bat
```

**2. Install dependencies:**

```bash
pip install pyside6 setuptools cython psutil orjson aioconsole
```

**3. Build the Cython Reactor:** The window needs it. It requires C++ compilation via Cython. Without it only the older pure Python engine works, from the command line (`python tests/CLI.py --engine`).

```bash
# Linux / macOS
bash scripts/build.sh

# Windows
scripts\build.bat
```

## Usage

**Run the Simulator with GUI:**

```bash
python main.py
```

**Command Line Interface (CLI):** Run the simulator in a headless state. Add `--engine` to use the pure Python engine.

```bash
python tests/CLI.py
```

---

## Structure

### I. Language and Backend Choice

**Python vs. Cython**

Python is a very easy language to work with and has versatile library support. However, it is a dynamically typed language that uses an interpreter. Interpreters are inherently slow, and Python's Object-Oriented Programming (OOP) relies completely on references. Because objects are scattered across memory (RAM), they must be fetched from random locations. This memory fragmentation is a major reason why Python is a poor choice when performance is a priority.

Cython, on the other hand, allows the use of compiled code alongside the interpreter. To run at native C++ speeds, the code must be "Python-proof"—written with C/C++ style and data types. Properly written code is crucial for Cython to reach its full potential; it must be completely free from Pythonic objects. Using Pythonic objects in the backend triggers the Global Interpreter Lock (GIL), which entirely negates the performance benefits of the compiled code.

### II. Core Optimizations and Data-Oriented Design

**Array of Structures (AOS) & Memory Management**

To achieve high performance, the cython backend utilizes Data-Oriented Design through an Array of Structures (AOS) approach. A special C++ struct is designed to hold data related to propagation and connections, acting as an extension to the standard Python gate.

This approach provides three major structural advantages:

- **Memory Locality:** Retrieving data from specific, contiguous places in memory (arrays and structs) is significantly faster than fetching it from random locations. The CPU actively tries to keep this array in its cache, improving performance over standard OOP.

- **Topological Compilation:** By topologically sorting the array using a modified Kahn's algorithm, the memory locations of the gates' data chunks can be manipulated. Gates are aligned in a topological manner. This levelized contiguous array saves bandwidth for large circuits.

- **Unique Identification:** The array naturally creates a unique ID (the array index) for every gate. This ID is used directly to dictate gates across UI updates, serialization, and propagation.

- **Linear sweep:** Levelized circuit is linear in nature, utilizing this we can handle multiple input toggles and simulate an entire circuit in a single array traversal. (Note: The UX aspect of this feature is still under construction and is currently only used to transition from design mode to simulate mode effectively optimizing it without disturbing the user).

### III. Circuit Evaluation and Simulation Engine

**Memoization and Forward Evaluation**

Each gate keeps a small counter instead of re-reading its inputs. The counter holds how many inputs are at the value that matters for that gate type: the zeros for AND, NAND and NOT, the ones for OR, NOR, XOR, XNOR and buffers. When a gate's output changes, it adjusts the counter of every gate it feeds by one.

The output then comes from a single rule for every gate type: `output = bool(counter & mask) ^ invert`. The mask keeps the whole counter for most gates and only its lowest bit for XOR and XNOR. The invert bit separates a gate from its opposite, such as OR and NOR. A gate with an unconnected input stays unknown.

This makes an evaluation O(1), whatever the number of inputs. It also avoids a cost that O(1) alone does not show: `B | C` is cheap for two inputs, but the program still has to fetch both input gates from memory to read their outputs. Here the counter, mask and output sit together in the gate's own 24-byte struct, so an evaluation does not touch the input gates at all.

**Clocks and Discrete Event Simulation**

Variables or inputs can be turned into clocks, each with its own start, HIGH and LOW delay (at least 1). The simulator uses a dedicated Task object that wraps gates (or gate locations) into delayed tasks, which execute when their time is up.

The entire system relies on a priority queue for artificial timing, with delays in picoseconds. The discrete event simulation system allows users to tweak timings at precise values, modifying clock pulses to see how pulse width solves race conditions.

**Real-World Glitches & Delays**

Every gate adds its own propagation delay relative to its input. This helps showcase real-world glitches, motivating users to design circuits remaining fully aware of the real-world hardware consequences of their design choices.

**Example:** When building an asynchronous mod-10 counter with reset pins, we may observe some glitches, specially when we load the timing diagram, we can see signals racing against the reset pin, a small pulse right before everything turns to 0.

**Oscillations**

Handling oscillations was one of the most complex challenges of the project. While traditional simulators simply count up to a static limit before throwing a warning (which can be wrong for a very large circuit), this simulator uses a limit that grows with the circuit. Reaching it is not an error: the simulation goes on with real gate delays. It propagates the simulation in batches so the system can display the oscillation to the user without hanging or crashing.

The limit rests on the pigeonhole principle. Changes travel in waves, and in a circuit without loops a change can pass each gate at most once. So more waves than gates means that a loop was travelled. The limit is the number of gates + 1 for circuits without loops and twice the number of gates by default, because latches can need more waves before they settle.

### IV. System Architecture and Integration

**UI Decoupling**

The UI is built entirely in Python, while the propagation function is strictly built in Cython (and must remain free of Python objects). To bridge this, a parallel array of UI elements is created, referencing the location attribute (the array index). These act as currencies between the frontend and backend.

During simulation, UI updates occur in between clock pulses. After propagation, indices are loaded into a deque accessed by the UI, which updates the elements asynchronously. This decoupling is achieved using parallel location integers and special intermediate functions that act as an API for the UI.

**IC Deserialization**

Integrated Circuit (IC) creation is designed to be minimal and nearly indistinguishable from a standard circuit. It strictly stores input pins, output pins, internal gates, and a full internal connection map. External pins are short-circuited, behaving like buffer gates visible to the UI. During propagation, the "IC" entity does not exist as a separate overhead layer.

During IC creation, a Breadth-First Search (BFS) traversal is performed to remove unnecessary internal gates and extra pins. For example, if four 1-bit full adders are connected to create a 4-bit full adder, all redundant internal pins from the unit ICs are removed. Only the strictly necessary external I/O pins remain, vastly reducing the size and entity cost of the final IC.

## Credits

- This project was developed and submitted as part of the Software Development course for our Bachelor's degree in Computer Science & Engineering.
- Thank you [Logisim](http://www.cburch.com/logisim/) for inspiring this project.

---

## License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

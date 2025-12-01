# CPU Scheduler Simulator with Real-time Visualization

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![C++17](https://img.shields.io/badge/C++-17-blue.svg)](https://isocpp.org/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-green.svg)](https://www.python.org/)

**Advanced Educational Project for CPU Scheduling Algorithm Simulation**

---

**Author:** Ahmed Fahmy  
**Institution:** Faculty of Computers and Information, Kafrelsheikh University  
**Level:** Fourth Year  
**Course:** Parallel Computing - Practice Exam Project

---

##  Overview

This project is a comprehensive CPU scheduling algorithm simulator built with C++ for the core simulation engine and Python for interactive real-time visualization. The project provides:

-  **5 Complete Scheduling Algorithms**: FCFS, SJF, SRTF, Round Robin, Preemptive Priority
-  **Real Thread-based Simulation**: Each process runs as an independent thread
-  **Preemption Support**: Using `condition_variable` and `atomic` flags
-  **Real-time Event Streaming**: Via TCP sockets in NDJSON format
-  **Single-File GUI Interface**: Easy-to-use Tkinter GUI - no command-line needed!
-  **Real-time Gantt Chart**: Live visualization with metrics display
-  **Scalable**: Supports 1000+ processes with adjustable playback speed
-  **One-Click Build & Run**: All operations through GUI buttons

##  Project Architecture

### Project Structure

```
project-root/
│
├── cpp/                          # C++ Scheduler Core
│   ├── include/                  # Header files
│   │   ├── process_sim.h         # Process structure with thread primitives
│   │   ├── scheduler.h           # Abstract Scheduler base class
│   │   ├── fcfs.h                # First-Come First-Served
│   │   ├── sjf.h                 # Shortest Job First
│   │   ├── srtf.h                # Shortest Remaining Time First
│   │   ├── rr.h                  # Round Robin (quantum=3)
│   │   ├── priority.h            # Preemptive Priority
│   │   └── logger.h              # TCP Event Logger (NDJSON)
│   │
│   ├── src/                      # Implementation files
│   │   ├── main.cpp              # CLI entry point
│   │   ├── process.cpp
│   │   ├── scheduler.cpp
│   │   ├── logger.cpp
│   │   ├── fcfs.cpp
│   │   ├── sjf.cpp
│   │   ├── srtf.cpp
│   │   ├── rr.cpp
│   │   └── priority.cpp
│   │
│   └── CMakeLists.txt            # Build configuration
│
├── python/                       # Python GUI & Tools
│   ├── scheduler_gui.py          # MAIN GUI - Single file for everything!
│   ├── generate_dataset.py       # Dataset generator (called by GUI)
│   └── requirements.txt          # Python dependencies (tkinter built-in)
│
├── datasets/                     # Sample datasets (auto-generated)
│   ├── sample_small.json         # 5 processes (demo)
│   ├── sample_medium.json        # 100 processes
│   ├── sample_large.json         # 1000 processes
│   ├── sample_xlarge.json        # 5000 processes
│   ├── sample_short_bursts.json  # 200 processes (1-20ms bursts)
│   └── sample_long_bursts.json   # 50 processes (100-1000ms bursts)
│
└── README.md                     # This file
```

### Data Flow

```
┌─────────────────┐
│  JSON Dataset   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│     C++ Scheduler Core              │
│  ┌──────────────────────────────┐   │
│  │  Process Threads             │   │
│  │  (std::thread + CV + mutex)  │   │
│  └──────────┬───────────────────┘   │
│             │                        │
│  ┌──────────▼───────────────────┐   │
│  │  Dispatcher Thread           │   │
│  │  (Scheduling Decisions)      │   │
│  └──────────┬───────────────────┘   │
│             │                        │
│  ┌──────────▼───────────────────┐   │
│  │  Event Logger                │   │
│  │  (TCP Server: NDJSON Stream) │   │
│  └──────────┬───────────────────┘   │
└─────────────┼───────────────────────┘
              │ TCP Socket (port 9000)
              │ Newline-delimited JSON
              ▼
┌─────────────────────────────────────┐
│     Python Visualizer               │
│  ┌──────────────────────────────┐   │
│  │  TCP Client                  │   │
│  │  (Event Queue)               │   │
│  └──────────┬───────────────────┘   │
│             │                        │
│  ┌──────────▼───────────────────┐   │
│  │  Gantt Animator              │   │
│  │  (Matplotlib FuncAnimation)  │   │
│  └──────────────────────────────┘   │
│             │                        │
│  ┌──────────▼───────────────────┐   │
│  │  Metrics Calculator          │   │
│  │  (Pandas DataFrame)          │   │
│  └──────────────────────────────┘   │
└─────────────────────────────────────┘
```

### Thread & Preemption Model

Each Process has:
- **Worker Thread**: Waits on `condition_variable` until signaled by the dispatcher to run
- **`should_run` flag**: `atomic<bool>` to control running/stopping
- **Simulated Burst**: Uses `std::this_thread::sleep_for()` to simulate real-time execution

**Preemption Mechanism**:
1. Dispatcher makes scheduling decision (which process runs now)
2. Sets `should_run = true` for the selected process
3. On preemption, sets `should_run = false` for the current process
4. Process stops at the condition_variable and waits for a new signal
5. Logs a `preempt` event to the logger

##  Requirements

### C++ Requirements
- **Compiler**: GCC 7+, Clang 5+, MSVC 2017+ (with C++17 support)
- **CMake**: 3.14 or higher
- **Platform**: Linux, macOS, Windows (WSL recommended for Windows)

### Python Requirements
- **Python**: 3.10 or higher
- **Packages**: Install dependencies with:
  ```bash
  pip install -r python/requirements.txt
  ```

##  Quick Start (3 Steps!)

###  The Easy Way - GUI Application

**Step 1: Install Python dependencies (one time only):**
```bash
pip install -r python/requirements.txt
```

**Step 2: Run the GUI:**
```bash
python python/scheduler_gui.py
```

That's it! The GUI will open and you can:
1.  Click **"Build C++ Scheduler"** to compile the project
2.  Click **"Generate Sample Datasets"** to create test data
3.  Select algorithm, dataset, and settings from dropdowns
4.  Click **"Start Simulation"** to run and visualize!

**No command-line arguments needed - everything is controlled through the UI!**

---

###  Manual Build (Advanced Users)

#### Build C++ Manually:

**Linux/macOS/WSL:**
```bash
cd cpp
mkdir build && cd build
cmake ..
cmake --build .
```

**Windows (Visual Studio):**
```powershell
cd cpp
mkdir build
cd build
cmake ..
cmake --build . --config Release
```

**Executable will be in**: `cpp/bin/scheduler` (or `scheduler.exe` on Windows)

#### Generate Datasets Manually:

```bash
cd python
python generate_dataset.py --preset
```

This creates 6 datasets:
- `sample_small.json` (5 processes)
- `sample_medium.json` (100 processes)
- `sample_large.json` (1000 processes)
- `sample_xlarge.json` (5000 processes)
- `sample_short_bursts.json` (200 processes, 1-20ms bursts)
- `sample_long_bursts.json` (50 processes, 100-1000ms bursts)

### 5️⃣ Command-line Options

#### C++ Scheduler:
```
--input <file>       : JSON input file (required)
--scheduler <type>   : FCFS | SJF | SRTF | RR | PRIORITY (required)
--port <port>        : TCP port (default: 9000)
--sim_unit <ms>      : Simulation time unit in milliseconds (default: 5)
--quantum <units>    : Time quantum for Round Robin (default: 3)
```
##  GUI Features

### Main Interface Sections:

**1. Status Panel**
- Shows if C++ executable is built and ready
- Displays current operation status

**2. Build Project**
- One-click CMake configuration and compilation
- Shows build progress in logs

**3. Dataset Management**
- Generate all 6 sample datasets with one click
- Browse for custom JSON datasets
- Dropdown to select active dataset

**4. Configuration Panel**
- **Scheduler Algorithm**: FCFS, SJF, SRTF, RR, PRIORITY
- **Time Quantum**: For Round Robin (1-20)
- **Simulation Speed**: Slider from 0.1x to 10x
- **Port**: TCP port selection (8000-10000)

**5. Visualization**
- **Real-time Gantt Chart**: Shows process execution timeline
- **Metrics Table**: Response, Waiting, Turnaround times
- **Summary Statistics**: Averages and totals
- **Logs**: Real-time event logging

### Advanced: Command-line Options

For advanced users who want to run components separately:

**C++ Scheduler:**
```
--input <file>       : JSON input file (required)
--scheduler <type>   : FCFS | SJF | SRTF | RR | PRIORITY (required)
--port <port>        : TCP port (default: 9000)
--sim_unit <ms>      : Simulation time unit in milliseconds (default: 5)
--quantum <units>    : Time quantum for Round Robin (default: 3)
```ime": 1234, "event": "start", "pid": 5, "remaining": 100, "arrival": 0, "burst": 100, "priority": 2, "scheduler": "SRTF"}
{"time": 1250, "event": "tick", "pid": 5, "remaining": 84, "arrival": 0, "burst": 100, "priority": 2, "scheduler": "SRTF"}
{"time": 1300, "event": "preempt", "pid": 5, "remaining": 34, "arrival": 0, "burst": 100, "priority": 2, "scheduler": "SRTF"}
{"time": 1400, "event": "resume", "pid": 5, "remaining": 34, "arrival": 0, "burst": 100, "priority": 2, "scheduler": "SRTF"}
{"time": 1434, "event": "finish", "pid": 5, "remaining": 0, "arrival": 0, "burst": 100, "priority": 2, "scheduler": "SRTF"}
```

#### Stats Events:
```json
{"time": 1235, "event": "stats", "cpu_busy": true, "ready_queue_len": 4}
```

### Event Types:
- **`start`**: Process started for the first time
- **`resume`**: Process resumed after preemption
- **`preempt`**: Process was preempted
- **`finish`**: Process completed
- **`tick`**: Time tick (heartbeat)
- **`stats`**: System statistics (CPU utilization, queue length)

##  Scheduling Algorithms

### 1. FCFS (First-Come First-Served)
- **Type**: Non-preemptive
- **Description**: Executes processes in order of arrival
- **Performance**: Simple, but may cause Convoy Effect

### 2. SJF (Shortest Job First)
- **Type**: Non-preemptive
- **Description**: Selects process with shortest burst time when CPU is available
- **Performance**: Reduces average Waiting Time, but may cause Starvation

### 3. SRTF (Shortest Remaining Time First)
- **Type**: Preemptive
- **Description**: Preempts current process if a process with shorter remaining time arrives
- **Performance**: Optimal for minimizing average Waiting Time

### 4. Round Robin (RR)
- **Type**: Preemptive
- **Description**: Each process gets a time quantum (default: 3 units)
- **Performance**: Fair, good for interactive systems

### 5. Preemptive Priority
- **Type**: Preemptive
- **Description**: Higher priority (lower number) preempts lower priority processes
- **Performance**: Supports process differentiation, but may cause Starvation

##  Calculated Metrics

- **Response Time**: الوقت من الوصول حتى بداية التنفيذ
- **Waiting Time**: الوقت الكلي في الانتظار (Turnaround - Burst)
- **Turnaround Time**: الوقت من الوصول حتى الانتهاء
- **CPU Utilization**: نسبة استخدام المعالج
- **Throughput**: عدد العمليات المكتملة لكل وحدة زمن

**Example Output:**
```
==========================================================================================
                               SCHEDULING METRICS
==========================================================================================
 PID  Arrival  Burst  Priority  Start  Finish  Response  Waiting  Turnaround
   0        0     20         2      0      20         0        0          20
   1        5     15         1     20      35        15       15          30
   2       10     30         3     35      65        25       25          55
   3       15     10         2     65      75        50       50          60
   4       20     25         4     75     100        55       55          80
   5       25     12         1    100     112        75       75          87
==========================================================================================

==========================================================================================
##  Usage Examples

### Example 1: Quick Demo (GUI)
1. Run `python python/scheduler_gui.py`
2. Click "Generate Sample Datasets"
3. Select `sample_small.json` from dropdown
4. Select `FCFS` algorithm
5. Click "Start Simulation"
6. Watch the real-time Gantt chart!

### Example 2: Compare Algorithms (GUI)
Run the same dataset with different algorithms:
- Try `FCFS` → See convoy effect with long processes
- Try `SRTF` → See optimal average waiting time
- Try `RR` → See fair time-sharing
- Compare metrics in the table!

### Example 3: Stress Test (GUI)
1. Select `sample_large.json` (1000 processes)
2. Choose `SRTF` algorithm
##  Testing & Custom Datasets

### Generate Custom Dataset:
```bash
python python/generate_dataset.py --num 500 --output datasets/custom_500.json --arrival-max 3000 --burst-min 5 --burst-max 150
```

Available options:
- `--num`: Number of processes
- `--output`: Output file path
- `--arrival-max`: Maximum arrival time
- `--burst-min`: Minimum burst time
- `--burst-max`: Maximum burst time
- `--preset`: Generate all 6 preset datasets

### Dataset Types Comparison:

| Dataset | Processes | Burst Range | Purpose |
|---------|-----------|-------------|---------|
| **sample_small** | 5 | 8-24 ms | Quick demos |
| **sample_medium** | 100 | 5-100 ms | Standard testing |
| **sample_large** | 1000 | 1-500 ms | Stress testing |
| **sample_xlarge** | 5000 | 1-1000 ms | Extreme testing |
| **sample_short_bursts** | 200 | 1-20 ms | Test responsiveness & context switching |
| **sample_long_bursts** | 50 | 100-1000 ms | Test preemption & convoy effect |

### Validation:
-  Verify that all processes finished (check metrics table)
-  Compare calculated metrics with manual calculations for small datasets
-  Ensure Gantt chart has no unexpected gaps
-  Check that metrics match algorithm characteristics (e.g., SRTF has lowest avg waiting time)

### Example 4: Priority with Long Bursts
```bash
python python/launcher.py --scheduler PRIORITY --input datasets/sample_long_bursts.json --speed 2.0
```

##  Testing

### Generate Custom Data:
```bash
python python/demo_large_dataset.py --num 500 --output datasets/custom_500.json --arrival-max 3000 --burst-min 5 --burst-max 150
```

### Performance Testing:
```bash
# Measure execution time
time ./cpp/bin/scheduler --input datasets/sample_large.json --scheduler SRTF --sim_unit 1
```

### Validation:
- Verify that all processes finished (`finish` events)
- Compare calculated metrics with manual calculations for small datasets
- Ensure Gantt chart has no unexpected gaps

##   Troubleshooting

### Problem: "Bind failed on port 9000"
**Solution**: 
- Port is in use. Use another port: `--port 9001`
- Or kill the process using the port:
  ```bash
  # Linux/macOS
  lsof -ti:9000 | xargs kill -9
  
  # Windows
  netstat -ano | findstr :9000
  taskkill /PID <PID> /F
### Problem: GUI not opening
**Solution**:
```bash
# Verify tkinter is installed (should be built-in)
python -m tkinter

# If not installed, install it:
# Ubuntu/Debian
sudo apt-get install python3-tk

# Fedora
### Problem: Slow with Large Datasets
**Solution**:
- Increase the **Simulation Speed** slider in GUI to 5x or 10x
- GUI automatically limits Gantt chart to 20 processes for performance
- For 5000+ processes, expect slower visualization (C++ simulation is still fast)
##  Advanced Features

### 1. Time Acceleration
Use the **Simulation Speed** slider in the GUI:
- 0.1x - 0.5x: Slow motion for detailed observation
- 1.0x: Real-time
- 2x - 5x: Fast playback for medium datasets
- 5x - 10x: Very fast for large datasets

### 2. Custom Port Configuration
Change the port in the GUI if 9000 is occupied:
- Default: 9000
- Range: 8000-10000
- Useful for running multiple simulations

### 3. Multiple Algorithm Comparison
Run the GUI multiple times with different algorithms on the same dataset to compare:
- Keep metrics from each run
- Compare response times, waiting times
- Analyze which algorithm works best for your workload Advanced Features

### 1. Time Acceleration
```bash
# For large datasets, reduce sim_unit and increase speed
./cpp/bin/scheduler --input datasets/sample_xlarge.json --scheduler SRTF --sim_unit 1 --port 9000
python python/viz/realtime_client.py --speed 20.0
```

##  Contributing

This is an educational project. Possible extensions:
-  Add new algorithms (Multi-level Queue, CFS, Lottery Scheduling)
-  Export metrics to CSV/Excel
-  Add algorithm comparison mode (run multiple algorithms side-by-side)
-  Add unit tests (Google Test for C++, pytest for Python)
-  Support multi-core simulation
-  Add CPU utilization graphs over time
-  Save/load simulation sessions
You can modify `metrics_table.py` to save results:
```python
df.to_csv('results.csv', index=False)
```

##  Educational Resources

- [Operating System Concepts - Silberschatz](https://www.os-book.com/)
- [Modern Operating Systems - Tanenbaum](https://www.pearson.com/us/higher-education/program/Tanenbaum-Modern-Operating-Systems-4th-Edition/PGM80736.html)
- [C++ Concurrency in Action](https://www.manning.com/books/c-plus-plus-concurrency-in-action-second-edition)

##  Contributing

This is an educational project. Possible extensions:
- Add new algorithms (Multi-level Queue, CFS)
- Improve visualization (3D plots, heatmaps)
- Add unit tests (Google Test)
- Support multi-core simulation
- Integration with pybind11 to run C++ inside Python

##  License

MIT License - Open source educational project

##  Author

**Important Notes:**

1. **GUI Simplicity**: The entire application runs from a single Python file (`scheduler_gui.py`) - no complex setup needed!

2. **Performance**: For very large datasets (5000+ processes), visualization may lag. Increase the speed slider for better performance.

3. **Platform Compatibility**:
   - Linux/macOS: Native support, excellent performance
   - Windows: Works great! Use PowerShell or CMD to run the GUI
   - WSL: Fully supported

4. **Network Protocol**: NDJSON is simple and easy to extend. C++ streams events, Python consumes them in real-time.

5. **Thread Safety**: All C++ operations are thread-safe using mutexes and atomics.

6. **No External Dependencies**: The GUI uses only built-in Python libraries (tkinter, socket, json, threading) - works out of the box!
2. **Platform Differences**:
   - Linux/macOS: Better performance with native pthreads
   - Windows: WSL recommended, or use Visual Studio 2019+

3. **Network Protocol**: NDJSON is simple and easy to extend. Can be replaced with MessagePack or Protocol Buffers for higher performance.

4. **Thread Safety**: All operations are thread-safe using mutexes and atomics.

---

** For Educational Purposes Only - Enjoy Learning! **

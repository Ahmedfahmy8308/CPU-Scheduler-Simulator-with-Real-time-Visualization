#!/usr/bin/env python3
"""
CPU Scheduler Simulator - Complete GUI Application
Single-file interface for building, running, and visualizing CPU scheduling algorithms
Author: Ahmed Fahmy (Ahmedfahmy8308)
Faculty of Computers and Information, Kafrelsheikh University
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from pathlib import Path
import subprocess
import threading
import socket
import json
import time
import sys
import queue

# Force UTF-8 encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


class SchedulerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("CPU Scheduler Simulator - Ahmed Fahmy")
        self.root.geometry("1000x800")
        
        # State variables
        self.cpp_process = None
        self.tcp_socket = None
        self.is_running = False
        self.processes = {}
        self.event_queue = queue.Queue()
        self.receiver_thread = None
        self.last_event_time = 0
        self.no_event_count = 0
        
        # Get project paths
        self.script_dir = Path(__file__).parent
        self.project_root = self.script_dir.parent
        self.datasets_dir = self.project_root / "datasets"
        
        self.create_widgets()
        self.check_status()
        self.show_welcome_message()
        self.update_dataset_for_scheduler()  # Initialize dataset filtering
        
    def create_widgets(self):
        """Create all UI components"""
        
        # ============= HEADER =============
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=100)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame,
            text=" CPU Scheduler Simulator",
            font=("Arial", 22, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack(pady=10)
        
        author_label = tk.Label(
            header_frame,
            text="Ahmed Fahmy (Ahmedfahmy8308) | Kafrelsheikh University\nParallel Computing Project",
            font=("Arial", 9),
            bg="#2c3e50",
            fg="#ecf0f1"
        )
        author_label.pack()
        
        # ============= MAIN CONTAINER =============
        main_container = tk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Controls (Fixed width, scrollable)
        left_panel_container = tk.Frame(main_container, width=420)
        left_panel_container.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5))
        left_panel_container.pack_propagate(False)  # Maintain fixed width
        
        # Add canvas for scrolling
        canvas = tk.Canvas(left_panel_container, width=400, highlightthickness=0)
        scrollbar = tk.Scrollbar(left_panel_container, orient="vertical", command=canvas.yview)
        left_panel = tk.Frame(canvas)
        
        left_panel.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas_frame = canvas.create_window((0, 0), window=left_panel, anchor="nw", width=400)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Bind mousewheel scrolling
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel only when mouse is over this canvas
        def on_left_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", on_left_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        
        # Right panel - Visualization & Logs
        right_panel = tk.Frame(main_container)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # ============= LEFT PANEL SECTIONS =============
        
        # Status Section
        status_frame = tk.LabelFrame(left_panel, text=" Status", font=("Arial", 10, "bold"), padx=10, pady=10)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_label = tk.Label(status_frame, text="Checking...", font=("Arial", 9), fg="#e67e22")
        self.status_label.pack()
        
        # Build Section
        build_frame = tk.LabelFrame(left_panel, text="🔨 Step 1: Build Project", font=("Arial", 10, "bold"), padx=10, pady=10)
        build_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.build_btn = ttk.Button(build_frame, text="Build C++ Scheduler", command=self.build_project)
        self.build_btn.pack(fill=tk.X, pady=5)
        
        # Dataset Section
        dataset_frame = tk.LabelFrame(left_panel, text=" Step 2: Dataset", font=("Arial", 10, "bold"), padx=10, pady=10)
        dataset_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(dataset_frame, text="Generate Sample Datasets", command=self.generate_datasets).pack(fill=tk.X, pady=2)
        
        tk.Label(dataset_frame, text="Select Dataset:", font=("Arial", 9)).pack(anchor=tk.W, pady=(10, 2))
        self.dataset_var = tk.StringVar()
        self.dataset_combo = ttk.Combobox(dataset_frame, textvariable=self.dataset_var, state="readonly")
        self.dataset_combo.pack(fill=tk.X, pady=2)
        self.refresh_datasets()
        
        ttk.Button(dataset_frame, text="Browse for Dataset...", command=self.browse_dataset).pack(fill=tk.X, pady=2)
        
        # Scheduler Configuration Section
        config_frame = tk.LabelFrame(left_panel, text="⚙️ Step 3: Configuration", font=("Arial", 10, "bold"), padx=10, pady=10)
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(config_frame, text="Scheduler Algorithm:", font=("Arial", 9)).pack(anchor=tk.W, pady=(5, 2))
        self.scheduler_var = tk.StringVar(value="SRTF")
        scheduler_combo = ttk.Combobox(
            config_frame,
            textvariable=self.scheduler_var,
            values=["FCFS", "SJF", "SRTF", "RR", "PRIORITY"],
            state="readonly"
        )
        scheduler_combo.pack(fill=tk.X, pady=2)
        
        # Bind scheduler change to update available datasets
        scheduler_combo.bind("<<ComboboxSelected>>", lambda e: self.update_dataset_for_scheduler())
        
        tk.Label(config_frame, text="Time Quantum (for RR):", font=("Arial", 9)).pack(anchor=tk.W, pady=(10, 2))
        self.quantum_var = tk.IntVar(value=3)
        tk.Spinbox(config_frame, from_=1, to=20, textvariable=self.quantum_var).pack(fill=tk.X, pady=2)
        
        tk.Label(config_frame, text="Simulation Speed:", font=("Arial", 9)).pack(anchor=tk.W, pady=(10, 2))
        self.speed_var = tk.DoubleVar(value=1.0)
        
        speed_frame = tk.Frame(config_frame)
        speed_frame.pack(fill=tk.X, pady=2)
        
        speed_scale = tk.Scale(
            speed_frame,
            from_=0.1,
            to=10.0,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            variable=self.speed_var,
            showvalue=0
        )
        speed_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.speed_label = tk.Label(speed_frame, text="1.0x", width=6, font=("Arial", 9, "bold"))
        self.speed_label.pack(side=tk.LEFT, padx=(5, 0))
        
        def update_speed_label(*args):
            speed = self.speed_var.get()
            self.speed_label.config(text=f"{speed:.1f}x")
        
        self.speed_var.trace('w', update_speed_label)
        
        tk.Label(config_frame, text="Port:", font=("Arial", 9)).pack(anchor=tk.W, pady=(10, 2))
        self.port_var = tk.IntVar(value=9000)
        tk.Spinbox(config_frame, from_=8000, to=10000, textvariable=self.port_var).pack(fill=tk.X, pady=2)
        
        # Run Section
        run_frame = tk.LabelFrame(left_panel, text=" Step 4: Run Simulation", font=("Arial", 10, "bold"), padx=10, pady=10)
        run_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Make the start button bigger and more visible
        self.run_btn = tk.Button(
            run_frame, 
            text=" START SIMULATION", 
            command=self.start_simulation,
            font=("Arial", 12, "bold"),
            bg="#27ae60",
            fg="white",
            activebackground="#229954",
            activeforeground="white",
            relief=tk.RAISED,
            bd=3,
            cursor="hand2"
        )
        self.run_btn.pack(fill=tk.X, pady=5, ipady=10)
        
        self.stop_btn = tk.Button(
            run_frame, 
            text="⏹️ STOP SIMULATION", 
            command=self.stop_simulation,
            font=("Arial", 10, "bold"),
            bg="#e74c3c",
            fg="white",
            state=tk.DISABLED,
            relief=tk.RAISED,
            bd=2
        )
        self.stop_btn.pack(fill=tk.X, pady=5, ipady=8)
        
        # ============= RIGHT PANEL SECTIONS =============
        
        # Gantt Chart (Text-based visualization)
        gantt_frame = tk.LabelFrame(right_panel, text=" Gantt Chart (Real-time)", font=("Arial", 10, "bold"), padx=10, pady=10)
        gantt_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Create container with grid layout for fixed headers
        gantt_container = tk.Frame(gantt_frame)
        gantt_container.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid
        gantt_container.grid_rowconfigure(1, weight=1)
        gantt_container.grid_columnconfigure(1, weight=1)
        
        # Top-left corner (empty space)
        corner_frame = tk.Frame(gantt_container, width=50, height=60, bg="white")
        corner_frame.grid(row=0, column=0, sticky="nsew")
        
        # Top header (time axis) - fixed horizontally
        self.gantt_header_canvas = tk.Canvas(gantt_container, height=60, bg="white", highlightthickness=0)
        self.gantt_header_canvas.grid(row=0, column=1, sticky="ew")
        
        # Left labels (process names) - fixed vertically  
        self.gantt_label_canvas = tk.Canvas(gantt_container, width=50, bg="white", highlightthickness=0)
        self.gantt_label_canvas.grid(row=1, column=0, sticky="ns")
        
        # Main chart area (scrollable)
        self.gantt_canvas = tk.Canvas(gantt_container, bg="white", highlightthickness=0)
        self.gantt_canvas.grid(row=1, column=1, sticky="nsew")
        
        # Horizontal scrollbar
        h_scrollbar = tk.Scrollbar(gantt_container, orient=tk.HORIZONTAL, command=self._on_h_scroll)
        h_scrollbar.grid(row=2, column=1, sticky="ew")
        
        # Vertical scrollbar
        v_scrollbar = tk.Scrollbar(gantt_container, orient=tk.VERTICAL, command=self._on_v_scroll)
        v_scrollbar.grid(row=1, column=2, sticky="ns")
        
        # Configure scroll commands
        self.gantt_canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)
        
        # Bind mousewheel only when mouse is over Gantt canvas
        def on_gantt_mousewheel(event):
            self.gantt_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            self.gantt_label_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        self.gantt_canvas.bind("<Enter>", lambda e: self.gantt_canvas.bind_all("<MouseWheel>", on_gantt_mousewheel))
        self.gantt_canvas.bind("<Leave>", lambda e: self.gantt_canvas.unbind_all("<MouseWheel>"))
        
        # Metrics Display
        metrics_frame = tk.LabelFrame(right_panel, text=" Metrics", font=("Arial", 10, "bold"), padx=10, pady=10)
        metrics_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.metrics_text = scrolledtext.ScrolledText(metrics_frame, height=10, font=("Courier", 9))
        self.metrics_text.pack(fill=tk.BOTH, expand=True)
        
        # Logs
        log_frame = tk.LabelFrame(right_panel, text="📋 Logs", font=("Arial", 10, "bold"), padx=10, pady=10)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, font=("Courier", 8))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
    def log(self, message, color="black"):
        """Add message to log window"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.log_text.update()
    
    def show_welcome_message(self):
        """Show helpful welcome message"""
        self.log("=" * 60)
        self.log("CPU Scheduler Simulator - Quick Guide")
        self.log("=" * 60)
        self.log("")
        self.log("IMPORTANT: Dataset Size Recommendations")
        self.log("  • FCFS: Works with ANY dataset size")
        self.log("  • SJF/SRTF/RR/PRIORITY: Use < 1000 processes")
        self.log("")
        self.log("Available Datasets:")
        self.log("  • sample_medium.json (100 processes) - Good for all algorithms")
        self.log("  • sample_short_bursts.json (200 processes) - Fast tasks")
        self.log("  • sample_long_bursts.json (50 processes) - Test preemption")
        self.log("  • sample_large.json (5000 processes) - FCFS ONLY!")
        self.log("  • sample_xlarge.json (10000 processes) - FCFS ONLY!")
        self.log("")
        self.log("Quick Start:")
        self.log("  1. Build C++ Scheduler (if not built)")
        self.log("  2. Select a dataset (try sample_medium.json first!)")
        self.log("  3. Choose scheduler algorithm")
        self.log("  4. Click START SIMULATION")
        self.log("")
        self.log("If simulation crashes:")
        self.log("  • Use smaller dataset (sample_medium.json)")
        self.log("  • Check logs below for error messages")
        self.log("  • Try FCFS first (most stable)")
        self.log("")
        self.log("=" * 60)
        self.log("")
        
    def check_status(self):
        """Check if C++ executable exists"""
        exe_path = self.find_scheduler_executable()
        if exe_path:
            self.status_label.config(text=f" Ready | Executable: {exe_path.name}", fg="green")
        else:
            self.status_label.config(text=" Not Built - Click 'Build C++ Scheduler'", fg="orange")
            
    def find_scheduler_executable(self):
        """Find compiled scheduler executable"""
        possible_paths = [
            self.project_root / "cpp/bin/Release/scheduler.exe",
            self.project_root / "cpp/bin/Debug/scheduler.exe",
            self.project_root / "cpp/bin/scheduler.exe",
            self.project_root / "cpp/bin/scheduler",
            self.project_root / "cpp/build/Release/scheduler.exe",
            self.project_root / "cpp/build/scheduler.exe",
        ]
        
        for path in possible_paths:
            if path.exists():
                return path
        return None
        
    def refresh_datasets(self):
        """Refresh dataset dropdown with process counts"""
        if not self.datasets_dir.exists():
            self.datasets_dir.mkdir(parents=True, exist_ok=True)
            
        dataset_files = sorted(self.datasets_dir.glob("*.json"))
        dataset_labels = []
        
        for f in dataset_files:
            try:
                with open(f, 'r') as file:
                    data = json.load(file)
                    count = len(data.get('processes', []))
                    dataset_labels.append(f"{f.name} ({count} processes)")
            except:
                dataset_labels.append(f.name)
        
        self.dataset_combo['values'] = dataset_labels
        if dataset_labels and not self.dataset_var.get():
            self.dataset_var.set(dataset_labels[0])
    
    def update_dataset_for_scheduler(self):
        """Update dataset dropdown based on selected scheduler"""
        if not self.datasets_dir.exists():
            return
        
        scheduler = self.scheduler_var.get()
        dataset_files = sorted(self.datasets_dir.glob("*.json"))
        dataset_labels = []
        
        # Define algorithm-specific dataset preferences
        algo_specific = {
            "FCFS": "fcfs_optimized.json",
            "SJF": "sjf_optimized.json",
            "SRTF": "srtf_optimized.json",
            "RR": "rr_optimized.json",
            "PRIORITY": "priority_optimized.json"
        }
        
        # Get the optimized dataset for current algorithm
        preferred_dataset = algo_specific.get(scheduler, "")
        
        for f in dataset_files:
            try:
                with open(f, 'r') as file:
                    data = json.load(file)
                    count = len(data.get('processes', []))
                    
                    # Check if this is the algorithm-optimized dataset
                    is_optimized = f.name == preferred_dataset
                    
                    # Filter datasets based on scheduler
                    if scheduler == "FCFS":
                        # FCFS can handle any size
                        label = f"{f.name} ({count} processes)"
                        if is_optimized:
                            label += " ⭐ OPTIMIZED"
                        dataset_labels.append(label)
                    else:
                        # Other schedulers: only datasets with < 1000 processes
                        if count < 1000:
                            label = f"{f.name} ({count} processes)"
                            if is_optimized:
                                label += " ⭐ OPTIMIZED"
                            dataset_labels.append(label)
            except:
                # If we can't read it, only show it for FCFS
                if scheduler == "FCFS":
                    dataset_labels.append(f.name)
        
        # Sort to put optimized dataset first
        dataset_labels.sort(key=lambda x: (0 if "⭐ OPTIMIZED" in x else 1, x))
        
        self.dataset_combo['values'] = dataset_labels
        
        # If current selection is not in new list, select first available (optimized one)
        current = self.dataset_var.get()
        if current not in dataset_labels and dataset_labels:
            self.dataset_var.set(dataset_labels[0])
            filename = dataset_labels[0].split('(')[0].strip()
            self.log(f"📌 Switched to {filename} (optimized for {scheduler})", "blue")
            
    def browse_dataset(self):
        """Browse for custom dataset file"""
        filename = filedialog.askopenfilename(
            title="Select Dataset",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialdir=self.datasets_dir
        )
        if filename:
            self.dataset_var.set(filename)
            
    def find_msbuild(self):
        """Find MSBuild executable for Visual Studio"""
        import os
        
        # Common Visual Studio paths
        vs_paths = [
            r"C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe",
            r"C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe",
            r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\MSBuild\Current\Bin\MSBuild.exe",
            r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Community\MSBuild\Current\Bin\MSBuild.exe",
            r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Professional\MSBuild\Current\Bin\MSBuild.exe",
            r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Enterprise\MSBuild\Current\Bin\MSBuild.exe",
        ]
        
        for path in vs_paths:
            if Path(path).exists():
                return path
        return None
    
    def build_project(self):
        """Build C++ project"""
        self.log("🔨 Building C++ project...")
        self.build_btn.config(state=tk.DISABLED)
        
        def build_thread():
            try:
                build_dir = self.project_root / "cpp" / "build"
                build_dir.mkdir(exist_ok=True)
                
                # Check if CMake is available
                cmake_available = False
                try:
                    cmake_check = subprocess.run(
                        ["cmake", "--version"],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    cmake_available = cmake_check.returncode == 0
                except (FileNotFoundError, subprocess.TimeoutExpired):
                    pass
                
                if not cmake_available:
                    self.log("  CMake not found in PATH, trying Visual Studio...", "orange")
                    
                    # Try to use Visual Studio directly
                    msbuild = self.find_msbuild()
                    if not msbuild:
                        self.log(" Neither CMake nor Visual Studio found!", "red")
                        self.log("Please install one of:", "red")
                        self.log("  1. CMake: winget install Kitware.CMake", "red")
                        self.log("  2. Visual Studio with C++ workload", "red")
                        self.build_btn.config(state=tk.NORMAL)
                        return
                    
                    self.log(f" Found Visual Studio at: {msbuild}")
                    
                    # Check if solution file exists
                    sln_file = build_dir / "CPUSchedulerSimulator.sln"
                    if not sln_file.exists():
                        self.log(" Solution file not found. CMake is required for first-time setup.", "red")
                        self.log("Install CMake: winget install Kitware.CMake", "red")
                        self.build_btn.config(state=tk.NORMAL)
                        return
                    
                    # Build with MSBuild
                    self.log("Building with Visual Studio MSBuild...")
                    result = subprocess.run(
                        [msbuild, str(sln_file), "/p:Configuration=Release"],
                        capture_output=True,
                        text=True,
                        timeout=300
                    )
                    
                    if result.returncode == 0:
                        self.log(" Build successful!")
                        self.log("Executable created in cpp/bin/Release/")
                        self.check_status()
                    else:
                        self.log(" Build failed:", "red")
                        self.log(result.stdout if result.stdout else result.stderr, "red")
                    
                    self.build_btn.config(state=tk.NORMAL)
                    return
                
                # Use CMake if available
                self.log("Running CMake configuration...")
                result = subprocess.run(
                    ["cmake", "..", "-DCMAKE_BUILD_TYPE=Release"],
                    cwd=build_dir,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if result.returncode != 0:
                    self.log(" CMake configuration failed:", "red")
                    self.log(result.stderr if result.stderr else result.stdout, "red")
                    self.build_btn.config(state=tk.NORMAL)
                    return
                
                self.log(" CMake configuration successful!")
                    
                # Build
                self.log("Compiling C++ code...")
                result = subprocess.run(
                    ["cmake", "--build", ".", "--config", "Release"],
                    cwd=build_dir,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    self.log(" Build successful!")
                    self.log("Executable created in cpp/bin/Release/")
                    self.check_status()
                else:
                    self.log(" Build failed:", "red")
                    self.log(result.stderr if result.stderr else result.stdout, "red")
                    
            except subprocess.TimeoutExpired:
                self.log(" Build timeout! Process took too long.", "red")
            except Exception as e:
                self.log(f" Build error: {e}", "red")
                import traceback
                self.log(traceback.format_exc(), "red")
            finally:
                self.build_btn.config(state=tk.NORMAL)
                
        threading.Thread(target=build_thread, daemon=True).start()
        
    def generate_datasets(self):
        """Generate sample datasets using external script"""
        self.log(" Generating sample datasets...")
        
        def generate():
            try:
                # Call the generate_dataset.py script with --preset flag
                generate_script = self.script_dir / "generate_dataset.py"
                
                if not generate_script.exists():
                    self.log(f" Error: generate_dataset.py not found at {generate_script}", "red")
                    return
                
                result = subprocess.run(
                    [sys.executable, str(generate_script), "--preset"],
                    cwd=self.script_dir,
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    # Parse output to show progress
                    for line in result.stdout.strip().split('\n'):
                        if line.strip():
                            self.log(line)
                    self.log(" All datasets generated successfully!")
                    self.refresh_datasets()
                else:
                    self.log(f" Error generating datasets:\n{result.stderr}", "red")
                    
            except Exception as e:
                self.log(f" Error: {e}", "red")
                
        threading.Thread(target=generate, daemon=True).start()
        
    def start_simulation(self):
        """Start the simulation"""
        # Stop any existing simulation first
        if self.cpp_process or self.is_running:
            self.log("  Stopping previous simulation...")
            self.stop_simulation()
            time.sleep(1)  # Wait for cleanup
        
        # Validate inputs
        exe_path = self.find_scheduler_executable()
        if not exe_path:
            messagebox.showerror("Error", "C++ executable not found! Please build the project first.")
            return
            
        dataset_file = self.dataset_var.get()
        if not dataset_file:
            messagebox.showerror("Error", "Please select a dataset!")
            return
        
        # Extract filename from label (e.g., "sample_large.json (5000 processes)" -> "sample_large.json")
        if '(' in dataset_file:
            dataset_file = dataset_file.split('(')[0].strip()
            
        # Resolve dataset path
        if not Path(dataset_file).is_absolute():
            dataset_file = str(self.datasets_dir / dataset_file)
            
        if not Path(dataset_file).exists():
            messagebox.showerror("Error", f"Dataset file not found: {dataset_file}")
            return
            
        # Check dataset size for non-FCFS schedulers
        scheduler = self.scheduler_var.get()
        if scheduler != "FCFS":
            try:
                with open(dataset_file, 'r') as f:
                    data = json.load(f)
                    process_count = len(data.get('processes', []))
                    
                    if process_count > 1000:
                        response = messagebox.askyesno(
                            "Large Dataset Warning",
                            f"  You selected {process_count} processes with {scheduler} scheduler.\n\n"
                            f"Preemptive schedulers (SJF, SRTF, RR, PRIORITY) may crash or run slowly with large datasets "
                            f"because they create one thread per process.\n\n"
                            f"Recommendations:\n"
                            f"• Use FCFS for large datasets (works well)\n"
                            f"• Use smaller datasets for other schedulers (< 1000 processes)\n\n"
                            f"Continue anyway?",
                            icon='warning'
                        )
                        if not response:
                            return
            except Exception as e:
                self.log(f"  Warning: Could not check dataset size: {e}", "orange")
            
        # Clear previous data
        self.processes = {}
        self.gantt_canvas.delete("all")
        self.metrics_text.delete(1.0, tk.END)
        
        # Update UI
        self.run_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.is_running = True
        
        # Start C++ scheduler
        self.log(f" Starting {self.scheduler_var.get()} scheduler...")
        self.log(f" Dataset: {Path(dataset_file).name}")
        
        def run_cpp():
            try:
                # Calculate simulation unit based on speed
                # Speed 0.1x (slow) = 50ms per tick (slower simulation)
                # Speed 1.0x (normal) = 5ms per tick
                # Speed 10.0x (fast) = 5ms per tick (but GUI updates faster)
                # Keep sim_unit constant, control speed via GUI refresh rate
                sim_unit = 5
                
                cmd = [
                    str(exe_path),
                    "--input", dataset_file,
                    "--scheduler", self.scheduler_var.get(),
                    "--port", str(self.port_var.get()),
                    "--sim_unit", str(sim_unit),
                    "--quantum", str(self.quantum_var.get())
                ]
                
                self.log(f" Command: {' '.join(cmd)}")
                self.log(f" Speed: {self.speed_var.get():.1f}x")
                
                self.cpp_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                self.log(f" Scheduler started on port {self.port_var.get()}")
                
                # Start a thread to capture C++ output
                def capture_output():
                    try:
                        for line in self.cpp_process.stdout:
                            if line.strip():
                                self.log(f"[C++] {line.strip()}")
                    except:
                        pass
                    
                    # Also capture stderr
                    try:
                        stderr_output = self.cpp_process.stderr.read()
                        if stderr_output.strip():
                            self.log(f"[C++ ERROR] {stderr_output.strip()}", "red")
                    except:
                        pass
                
                threading.Thread(target=capture_output, daemon=True).start()
                
                # Wait a moment for server to start
                time.sleep(1)
                
                # Connect TCP client
                self.connect_and_visualize()
                
            except Exception as e:
                self.log(f" Error starting scheduler: {e}", "red")
                import traceback
                self.log(traceback.format_exc(), "red")
                self.stop_simulation()
                
        threading.Thread(target=run_cpp, daemon=True).start()
        
    def connect_and_visualize(self):
        """Connect to TCP server and start visualization"""
        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.settimeout(30)  # 30 second timeout for connection
            self.tcp_socket.connect(("localhost", self.port_var.get()))
            self.tcp_socket.settimeout(None)  # Remove timeout after connection
            self.log(" Connected to TCP server")
            
            # Start receiver thread
            self.receiver_thread = threading.Thread(target=self.receive_events, daemon=True)
            self.receiver_thread.start()
            
            # Start visualization update loop
            self.update_visualization()
            
        except socket.timeout:
            self.log(f" Connection timeout - C++ server not responding", "red")
            self.stop_simulation()
        except Exception as e:
            self.log(f" Connection failed: {e}", "red")
            self.stop_simulation()
            
    def receive_events(self):
        """Receive events from TCP socket"""
        buffer = ""
        try:
            while self.is_running:
                data = self.tcp_socket.recv(4096).decode('utf-8')
                if not data:
                    self.log("  TCP connection closed by server")
                    break
                    
                buffer += data
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        try:
                            event = json.loads(line)
                            self.event_queue.put(event)
                        except json.JSONDecodeError as e:
                            self.log(f"  JSON decode error: {e} | Line: {line[:100]}", "orange")
                            
        except Exception as e:
            if self.is_running:
                self.log(f"  Connection lost: {e}", "orange")
                
                # Check if C++ process died
                if self.cpp_process:
                    retcode = self.cpp_process.poll()
                    if retcode is not None:
                        self.log(f" C++ process exited with code: {retcode}", "red")
                        # Try to get any remaining error output
                        try:
                            stderr = self.cpp_process.stderr.read()
                            if stderr:
                                self.log(f"[C++ STDERR]: {stderr}", "red")
                        except:
                            pass
        finally:
            self.event_queue.put(None)  # Signal completion
            
    def process_event(self, event):
        """Process a single event"""
        event_type = event.get('event')
        pid = event.get('pid')
        time = event.get('time', 0)
        
        # Initialize process if needed
        if pid is not None and pid not in self.processes:
            self.processes[pid] = {
                'id': pid,
                'arrival': event.get('arrival', 0),
                'burst': event.get('burst', 0),
                'priority': event.get('priority', 0),
                'start_time': None,
                'finish_time': None,
                'segments': []
            }
        
        # Update process data if provided in event (some events include this)
        if pid in self.processes:
            if 'arrival' in event and event['arrival'] > 0:
                self.processes[pid]['arrival'] = event['arrival']
            if 'burst' in event and event['burst'] > 0:
                self.processes[pid]['burst'] = event['burst']
            if 'priority' in event:
                self.processes[pid]['priority'] = event['priority']
            
        # Update based on event type
        if event_type == 'start':
            self.processes[pid]['start_time'] = time
            self.processes[pid]['current_segment_start'] = time
            
        elif event_type == 'resume':
            self.processes[pid]['current_segment_start'] = time
            
        elif event_type == 'preempt':
            start = self.processes[pid].get('current_segment_start')
            if start is not None:
                self.processes[pid]['segments'].append((start, time))
                
        elif event_type == 'finish':
            start = self.processes[pid].get('current_segment_start')
            if start is not None:
                self.processes[pid]['segments'].append((start, time))
            self.processes[pid]['finish_time'] = time
            
    def update_visualization(self):
        """Update visualization with new events"""
        if not self.is_running:
            return
            
        # Process events from queue
        event_count = 0
        completion_signal = False
        had_events = False
        
        while not self.event_queue.empty() and event_count < 50:
            event = self.event_queue.get()
            if event is None:  # Completion signal
                completion_signal = True
                break
            self.process_event(event)
            event_count += 1
            had_events = True
            self.no_event_count = 0
        
        # If we got completion signal, process remaining events
        if completion_signal:
            while not self.event_queue.empty():
                event = self.event_queue.get()
                if event is not None:
                    self.process_event(event)
            self.finalize_simulation()
            return
        
        # Auto-stop if no events for a while (simulation might be stuck/complete)
        if not had_events:
            self.no_event_count += 1
            
            # Check if all processes are finished
            if self.processes:
                all_finished = all(
                    p.get('finish_time') is not None 
                    for p in self.processes.values()
                )
                
                if all_finished:
                    self.log(" All processes completed - stopping simulation")
                    self.finalize_simulation()
                    return
                
                # If no events for 50 cycles (5 seconds), assume crash
                if self.no_event_count > 50:
                    self.log("  No events received for 5 seconds - simulation may have crashed", "orange")
                    self.finalize_simulation()
                    return
            
        # Update Gantt chart
        self.draw_gantt()
        
        # Schedule next update - HIGHER speed = SHORTER delay (faster updates)
        # Speed 0.1x → 1000ms delay (very slow)
        # Speed 1.0x → 100ms delay (normal)
        # Speed 10.0x → 10ms delay (very fast)
        base_delay = 100  # milliseconds at 1.0x speed
        delay = int(base_delay / self.speed_var.get())
        self.root.after(delay, self.update_visualization)
    
    def _on_h_scroll(self, *args):
        """Synchronize horizontal scrolling between main canvas and header"""
        self.gantt_canvas.xview(*args)
        self.gantt_header_canvas.xview(*args)
    
    def _on_v_scroll(self, *args):
        """Synchronize vertical scrolling between main canvas and labels"""
        self.gantt_canvas.yview(*args)
        self.gantt_label_canvas.yview(*args)
        
    def draw_gantt(self):
        """Draw Gantt chart on canvas with fixed headers"""
        self.gantt_canvas.delete("all")
        self.gantt_header_canvas.delete("all")
        self.gantt_label_canvas.delete("all")
        
        if not self.processes:
            return
            
        # Get canvas dimensions
        width = self.gantt_canvas.winfo_width()
        height = self.gantt_canvas.winfo_height()
        
        if width < 10:  # Not yet rendered
            width = 800
        if height < 10:
            height = 600
            
        # Calculate time range
        max_time = max((p.get('finish_time') or 0) for p in self.processes.values())
        if max_time == 0:
            max_time = 100
            
        # Draw ALL processes (make canvas scrollable)
        process_list = sorted(self.processes.values(), key=lambda p: p['id'])
        total_processes = len(process_list)
        
        if not process_list:
            return
            
        # Fixed row height for consistency
        row_height = 25
        padding_right = 100
        
        # Calculate pixels per millisecond for scaling
        # Adjust scale based on dataset size for better visibility
        if total_processes > 100:
            pixels_per_ms = 0.5  # Smaller scale for large datasets
        elif total_processes > 50:
            pixels_per_ms = 1.0
        else:
            pixels_per_ms = 2.0  # Larger scale for small datasets
        
        # Calculate total canvas width based on max time
        chart_width = max(1200, int((max_time * pixels_per_ms) + padding_right))
        chart_height = total_processes * row_height + 20
        
        # Configure scroll regions
        self.gantt_canvas.configure(scrollregion=(0, 0, chart_width, chart_height))
        self.gantt_header_canvas.configure(scrollregion=(0, 0, chart_width, 60))
        self.gantt_label_canvas.configure(scrollregion=(0, 0, 50, chart_height))
        
        # ============= FIXED TIME AXIS (Header Canvas) =============
        header_canvas = self.gantt_header_canvas
        
        # Title on header
        header_canvas.create_text(
            chart_width // 2, 10,
            text=f"Gantt Chart - {total_processes} Processes (Scale: {pixels_per_ms}px/ms)",
            font=("Arial", 11, "bold"),
            fill="black"
        )
        
        # Draw time axis line
        axis_y = 35
        chart_end_x = chart_width - padding_right
        
        header_canvas.create_line(
            0, axis_y, chart_end_x, axis_y,
            fill="#7f8c8d", width=2
        )
        
        # Calculate time interval for markers based on scale
        time_interval = max(1, max_time // 20)  # About 20 markers
        if time_interval < 10:
            time_interval = max(1, (max_time // 10))
        
        # Round to nice numbers
        if time_interval > 100:
            time_interval = ((time_interval + 99) // 100) * 100
        elif time_interval > 10:
            time_interval = ((time_interval + 9) // 10) * 10
        
        # Draw time markers on header
        for t in range(0, max_time + 1, time_interval):
            x = t * pixels_per_ms
            
            # Tick mark
            header_canvas.create_line(
                x, axis_y - 5, x, axis_y + 5,
                fill="#34495e", width=2
            )
            
            # Time label
            header_canvas.create_text(
                x, axis_y - 12,
                text=str(t),
                font=("Arial", 8, "bold"),
                fill="#2c3e50"
            )
        
        # Time axis label on header
        header_canvas.create_text(
            chart_end_x + 5, axis_y,
            text="Time (ms)",
            font=("Arial", 8, "italic"),
            fill="#7f8c8d",
            anchor=tk.W
        )
        
        # ============= DRAW PROCESS BARS AND LABELS =============
        colors = ["#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6", 
                  "#1abc9c", "#e67e22", "#34495e", "#16a085", "#c0392b"]
        
        label_canvas = self.gantt_label_canvas
        
        for i, proc in enumerate(process_list):
            y = i * row_height + 5
            color = colors[proc['id'] % len(colors)]
            
            # Draw process label on FIXED left canvas
            label_canvas.create_text(
                25, y + row_height // 2,
                text=f"P{proc['id']}",
                font=("Arial", 9, "bold"),
                fill="black"
            )
            
            # Draw segments on MAIN scrollable canvas
            for start, end in proc['segments']:
                burst_duration = end - start
                
                # Calculate positions based on actual time with scaling
                x1 = start * pixels_per_ms
                x2 = end * pixels_per_ms
                
                # Width is now proportional to burst duration
                segment_width = burst_duration * pixels_per_ms
                
                # Make sure segment is visible (minimum 1px wide)
                if segment_width < 1:
                    x2 = x1 + 1
                
                self.gantt_canvas.create_rectangle(
                    x1, y, x2, y + row_height - 5,
                    fill=color,
                    outline="black",
                    width=1
                )
                
                # Add time labels inside segments
                segment_width = x2 - x1
                if segment_width > 50:
                    # Large segments: show start-end time
                    self.gantt_canvas.create_text(
                        (x1 + x2) / 2, y + row_height // 2,
                        text=f"{start}-{end}",
                        font=("Arial", 7),
                        fill="white"
                    )
                elif segment_width > 20:
                    # Medium segments: show duration
                    self.gantt_canvas.create_text(
                        (x1 + x2) / 2, y + row_height // 2,
                        text=f"{end-start}",
                        font=("Arial", 6),
                        fill="white"
                    )
                
    def finalize_simulation(self):
        """Finalize and show metrics"""
        self.log(" Simulation completed!")
        self.log(f" Processing {len(self.processes)} processes...")
        self.is_running = False
        
        # Final Gantt update
        self.draw_gantt()
        
        # Calculate metrics
        self.calculate_and_display_metrics()
        
        # Update UI
        self.run_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
    def calculate_and_display_metrics(self):
        """Calculate and display final metrics"""
        self.metrics_text.delete(1.0, tk.END)
        
        if not self.processes:
            self.metrics_text.insert(tk.END, "No processes to analyze.\n")
            self.log("  No process data received from scheduler")
            return
        
        # Count processes with complete data
        complete_count = sum(1 for p in self.processes.values() 
                            if p['start_time'] is not None and p['finish_time'] is not None)
        
        self.log(f" Found {complete_count}/{len(self.processes)} processes with complete data")
            
        metrics = []
        total_turnaround = 0
        total_waiting = 0
        total_response = 0
        skipped = 0
        
        for proc in sorted(self.processes.values(), key=lambda p: p['id']):
            if proc['start_time'] is None or proc['finish_time'] is None:
                skipped += 1
                continue
            
            # Use actual burst from process data
            arrival = proc['arrival']
            burst = proc['burst']
            start = proc['start_time']
            finish = proc['finish_time']
            
            response = start - arrival
            turnaround = finish - arrival
            waiting = turnaround - burst
            
            total_response += response
            total_turnaround += turnaround
            total_waiting += waiting
            
            metrics.append({
                'pid': proc['id'],
                'arrival': arrival,
                'burst': burst,
                'response': response,
                'waiting': waiting,
                'turnaround': turnaround
            })
        
        if skipped > 0:
            self.log(f"  Skipped {skipped} processes without complete timing data")
            
        if not metrics:
            self.metrics_text.insert(tk.END, "No complete process data available.\n")
            self.metrics_text.insert(tk.END, "This may happen if the simulation was interrupted.\n")
            return
            
        # Display table (limit to first 50 for readability)
        display_metrics = metrics[:50]
        
        self.metrics_text.insert(tk.END, "="*70 + "\n")
        self.metrics_text.insert(tk.END, f"{'PID':<5} {'Arrival':<10} {'Burst':<10} {'Response':<10} {'Waiting':<10} {'Turnaround':<10}\n")
        self.metrics_text.insert(tk.END, "="*70 + "\n")
        
        for m in display_metrics:
            self.metrics_text.insert(
                tk.END,
                f"{m['pid']:<5} {m['arrival']:<10} {m['burst']:<10} {m['response']:<10} {m['waiting']:<10} {m['turnaround']:<10}\n"
            )
        
        if len(metrics) > 50:
            self.metrics_text.insert(tk.END, f"\n... and {len(metrics) - 50} more processes\n")
            
        # Summary
        count = len(metrics)
        self.metrics_text.insert(tk.END, "="*70 + "\n")
        self.metrics_text.insert(tk.END, f"\nTotal Processes: {count}\n")
        self.metrics_text.insert(tk.END, f"Average Response Time:    {total_response/count:.2f} ms\n")
        self.metrics_text.insert(tk.END, f"Average Waiting Time:     {total_waiting/count:.2f} ms\n")
        self.metrics_text.insert(tk.END, f"Average Turnaround Time:  {total_turnaround/count:.2f} ms\n")
        
        self.log(f" Metrics calculated for {count} processes")
            
    def stop_simulation(self):
        """Stop the simulation"""
        self.log(" Stopping simulation...")
        self.is_running = False
        
        # Close TCP connection first
        if self.tcp_socket:
            try:
                self.tcp_socket.shutdown(socket.SHUT_RDWR)
            except:
                pass
            try:
                self.tcp_socket.close()
            except:
                pass
            self.tcp_socket = None
            self.log(" TCP connection closed")
                
        # Kill C++ process forcefully (it runs in infinite loop)
        if self.cpp_process:
            try:
                # First try terminate
                self.cpp_process.terminate()
                try:
                    self.cpp_process.wait(timeout=1)
                    self.log(" C++ scheduler stopped")
                except subprocess.TimeoutExpired:
                    # Force kill if terminate doesn't work
                    self.log("  Force killing C++ scheduler...")
                    self.cpp_process.kill()
                    try:
                        self.cpp_process.wait(timeout=2)
                        self.log(" C++ scheduler killed")
                    except:
                        # On Windows, use taskkill as last resort
                        try:
                            subprocess.run(['taskkill', '/F', '/T', '/PID', str(self.cpp_process.pid)], 
                                         capture_output=True, timeout=2)
                            self.log(" Process tree killed via taskkill")
                        except:
                            pass
            except Exception as e:
                self.log(f"  Error stopping process: {e}", "orange")
            finally:
                self.cpp_process = None
                    
        self.log("⏹️ Simulation stopped")
        self.run_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
    def on_closing(self):
        """Handle window close"""
        self.stop_simulation()
        self.root.destroy()


def main():
    root = tk.Tk()
    
    # Configure style
    style = ttk.Style()
    style.theme_use('clam')
    
    app = SchedulerGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()

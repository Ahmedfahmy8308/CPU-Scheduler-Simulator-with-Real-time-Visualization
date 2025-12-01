"""
Generate large datasets for stress testing the scheduler.
Creates JSON files with hundreds or thousands of processes.
"""

import json
import random
import argparse
from pathlib import Path


def generate_dataset(num_processes: int, 
                     arrival_range: tuple = (0, 5000),
                     burst_range: tuple = (10, 200),
                     max_priority: int = 5,
                     output_file: str = None):
    """
    Generate a random dataset of processes.
    
    Args:
        num_processes: Number of processes to generate
        arrival_range: (min, max) arrival times in ms
        burst_range: (min, max) burst times in ms
        max_priority: Maximum priority value (0 = highest)
        output_file: Output JSON file path
    """
    processes = []
    
    for i in range(num_processes):
        proc = {
            "id": i,
            "arrival": random.randint(*arrival_range),
            "burst": random.randint(*burst_range),
            "priority": random.randint(0, max_priority)
        }
        processes.append(proc)
    
    # Sort by arrival time for better visualization
    processes.sort(key=lambda p: p['arrival'])
    
    # Reassign IDs after sorting
    for i, proc in enumerate(processes):
        proc['id'] = i
    
    dataset = {"processes": processes}
    
    if output_file:
        with open(output_file, 'w') as f:
            json.dump(dataset, f, indent=2)
        print(f"Generated {num_processes} processes -> {output_file}")
    
    return dataset


def generate_stress_test_datasets():
    """Generate multiple predefined datasets optimized for each algorithm"""
    # Get the datasets directory (parent/datasets)
    datasets_dir = Path(__file__).parent.parent / "datasets"
    
    # Create datasets directory if it doesn't exist
    datasets_dir.mkdir(parents=True, exist_ok=True)
    
    # Small general dataset (20 processes)
    generate_dataset(
        num_processes=20,
        arrival_range=(0, 100),
        burst_range=(10, 50),
        output_file=str(datasets_dir / "sample_small.json")
    )
    
    # Medium general dataset (50 processes)
    generate_dataset(
        num_processes=50,
        arrival_range=(0, 300),
        burst_range=(5, 80),
        output_file=str(datasets_dir / "sample_medium.json")
    )
    
    # Large dataset - max 100 processes
    generate_dataset(
        num_processes=100,
        arrival_range=(0, 500),
        burst_range=(5, 100),
        output_file=str(datasets_dir / "sample_large.json")
    )
    
    # FCFS optimized: Sequential arrivals, varied burst times
    generate_dataset(
        num_processes=30,
        arrival_range=(0, 50),
        burst_range=(10, 60),
        output_file=str(datasets_dir / "fcfs_optimized.json")
    )
    
    # SJF optimized: Mix of short and long jobs
    generate_dataset(
        num_processes=40,
        arrival_range=(0, 80),
        burst_range=(5, 100),
        output_file=str(datasets_dir / "sjf_optimized.json")
    )
    
    # SRTF optimized: Staggered arrivals with varying burst times
    generate_dataset(
        num_processes=35,
        arrival_range=(0, 150),
        burst_range=(10, 80),
        output_file=str(datasets_dir / "srtf_optimized.json")
    )
    
    # Round Robin optimized: Similar burst times, close arrivals
    generate_dataset(
        num_processes=45,
        arrival_range=(0, 100),
        burst_range=(20, 60),
        output_file=str(datasets_dir / "rr_optimized.json")
    )
    
    # Priority optimized: Wide priority range, varied burst times
    generate_dataset(
        num_processes=50,
        arrival_range=(0, 120),
        burst_range=(10, 70),
        max_priority=10,
        output_file=str(datasets_dir / "priority_optimized.json")
    )
    
    print("\nAll datasets generated successfully!")
    print(f"Location: {datasets_dir.absolute()}")
    print(f"\nDataset summary:")
    print(f"  - sample_small.json: 20 processes (general testing)")
    print(f"  - sample_medium.json: 50 processes (general testing)")
    print(f"  - sample_large.json: 100 processes (max size)")
    print(f"  - fcfs_optimized.json: 30 processes (FCFS algorithm)")
    print(f"  - sjf_optimized.json: 40 processes (SJF algorithm)")
    print(f"  - srtf_optimized.json: 35 processes (SRTF algorithm)")
    print(f"  - rr_optimized.json: 45 processes (Round Robin algorithm)")
    print(f"  - priority_optimized.json: 50 processes (Priority algorithm)")


def main():
    parser = argparse.ArgumentParser(description='Generate CPU scheduler test datasets')
    parser.add_argument('--num', type=int, help='Number of processes to generate')
    parser.add_argument('--output', type=str, help='Output JSON file')
    parser.add_argument('--preset', action='store_true', 
                       help='Generate all preset datasets (small, medium, large, etc.)')
    parser.add_argument('--arrival-max', type=int, default=5000,
                       help='Maximum arrival time (ms)')
    parser.add_argument('--burst-min', type=int, default=10,
                       help='Minimum burst time (ms)')
    parser.add_argument('--burst-max', type=int, default=200,
                       help='Maximum burst time (ms)')
    
    args = parser.parse_args()
    
    if args.preset:
        generate_stress_test_datasets()
    elif args.num and args.output:
        generate_dataset(
            num_processes=args.num,
            arrival_range=(0, args.arrival_max),
            burst_range=(args.burst_min, args.burst_max),
            output_file=args.output
        )
    else:
        parser.print_help()


if __name__ == '__main__':
    main()

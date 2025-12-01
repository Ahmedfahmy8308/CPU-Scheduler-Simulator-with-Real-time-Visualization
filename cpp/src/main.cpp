#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <memory>
#include <vector>
#include <chrono>
#include <thread>
#include "process_sim.h"
#include "scheduler.h"
#include "fcfs.h"
#include "sjf.h"
#include "srtf.h"
#include "rr.h"
#include "priority.h"
#include "logger.h"

// Simple JSON parser for process list
std::vector<std::shared_ptr<Process>> parse_processes(const std::string &json_content)
{
  std::vector<std::shared_ptr<Process>> procs;

  // Find "processes" array
  size_t arr_start = json_content.find("\"processes\"");
  if (arr_start == std::string::npos)
  {
    std::cerr << "Error: 'processes' array not found in JSON\n";
    return procs;
  }

  size_t bracket_start = json_content.find('[', arr_start);
  size_t bracket_end = json_content.find(']', bracket_start);

  std::string array_content = json_content.substr(bracket_start + 1, bracket_end - bracket_start - 1);

  // Parse each process object
  size_t pos = 0;
  while ((pos = array_content.find('{', pos)) != std::string::npos)
  {
    size_t obj_end = array_content.find('}', pos);
    std::string obj = array_content.substr(pos, obj_end - pos + 1);

    // Extract fields
    int id = -1, arrival = 0, burst = 0, priority = 0;

    auto extract_value = [&](const std::string &key) -> int
    {
      size_t key_pos = obj.find("\"" + key + "\"");
      if (key_pos == std::string::npos)
        return 0;
      size_t colon = obj.find(':', key_pos);
      size_t comma = obj.find_first_of(",}", colon);
      std::string val_str = obj.substr(colon + 1, comma - colon - 1);
      return std::stoi(val_str);
    };

    id = extract_value("id");
    arrival = extract_value("arrival");
    burst = extract_value("burst");
    priority = extract_value("priority");

    if (id >= 0 && burst > 0)
    {
      procs.push_back(std::make_shared<Process>(id, arrival, burst, priority));
    }

    pos = obj_end + 1;
  }

  return procs;
}

void print_usage(const char *prog_name)
{
  std::cout << "Usage: " << prog_name << " [options]\n"
            << "Options:\n"
            << "  --input <file>       JSON input file with process list (required)\n"
            << "  --scheduler <type>   Scheduler type: FCFS, SJF, SRTF, RR, PRIORITY (required)\n"
            << "  --port <port>        TCP port for event streaming (default: 9000)\n"
            << "  --sim_unit <ms>      Simulation time unit in ms (default: 5)\n"
            << "  --quantum <units>    Time quantum for Round Robin (default: 3)\n"
            << "  --help               Show this help message\n";
}

int main(int argc, char *argv[])
{
  std::string input_file;
  std::string scheduler_type;
  int port = 9000;
  int sim_unit = 5;
  int quantum = 3;

  // Parse command-line arguments
  for (int i = 1; i < argc; i++)
  {
    std::string arg = argv[i];

    if (arg == "--help")
    {
      print_usage(argv[0]);
      return 0;
    }
    else if (arg == "--input" && i + 1 < argc)
    {
      input_file = argv[++i];
    }
    else if (arg == "--scheduler" && i + 1 < argc)
    {
      scheduler_type = argv[++i];
    }
    else if (arg == "--port" && i + 1 < argc)
    {
      port = std::stoi(argv[++i]);
    }
    else if (arg == "--sim_unit" && i + 1 < argc)
    {
      sim_unit = std::stoi(argv[++i]);
    }
    else if (arg == "--quantum" && i + 1 < argc)
    {
      quantum = std::stoi(argv[++i]);
    }
  }

  if (input_file.empty() || scheduler_type.empty())
  {
    std::cerr << "Error: Missing required arguments\n";
    print_usage(argv[0]);
    return 1;
  }

  // Read input file
  std::ifstream ifs(input_file);
  if (!ifs)
  {
    std::cerr << "Error: Cannot open input file: " << input_file << "\n";
    return 1;
  }

  std::stringstream buffer;
  buffer << ifs.rdbuf();
  std::string json_content = buffer.str();

  // Parse processes
  auto processes = parse_processes(json_content);
  if (processes.empty())
  {
    std::cerr << "Error: No valid processes found in input file\n";
    return 1;
  }

  std::cout << "Loaded " << processes.size() << " processes\n";

  // Create scheduler
  std::unique_ptr<Scheduler> scheduler;

  if (scheduler_type == "FCFS")
  {
    scheduler = std::make_unique<FCFSScheduler>(sim_unit);
  }
  else if (scheduler_type == "SJF")
  {
    scheduler = std::make_unique<SJFScheduler>(sim_unit);
  }
  else if (scheduler_type == "SRTF")
  {
    scheduler = std::make_unique<SRTFScheduler>(sim_unit);
  }
  else if (scheduler_type == "RR")
  {
    scheduler = std::make_unique<RoundRobinScheduler>(quantum, sim_unit);
  }
  else if (scheduler_type == "PRIORITY")
  {
    scheduler = std::make_unique<PriorityScheduler>(sim_unit);
  }
  else
  {
    std::cerr << "Error: Unknown scheduler type: " << scheduler_type << "\n";
    return 1;
  }

  // Setup logger
  auto logger = std::make_shared<EventLogger>(port);
  scheduler->set_logger(logger);

  std::cout << "Starting TCP event logger on port " << port << "...\n";
  logger->start();

  // Wait for client connection with timeout
  std::cout << "Waiting for visualization client to connect...\n";
  int timeout_count = 0;
  while (!logger->is_client_connected())
  {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    timeout_count++;
    if (timeout_count > 300) // 30 seconds timeout
    {
      std::cerr << "Error: Client connection timeout after 30 seconds\n";
      logger->stop();
      return 1;
    }
  }

  std::cout << "Client connected! Starting simulation...\n";

  // Add processes to scheduler
  for (auto &p : processes)
  {
    scheduler->add_process(p);
  }

  // Run scheduler
  scheduler->run();

  // Wait for scheduler to complete
  std::cout << "Simulation running...\n";
  std::cout.flush();
  while (scheduler->is_running())
  {
    std::this_thread::sleep_for(std::chrono::milliseconds(500));
  }

  std::cout << "Simulation loop exited. Scheduler reports not running.\n";
  std::cout.flush();

  // Give more time for final events to be sent and processed
  std::this_thread::sleep_for(std::chrono::seconds(2));

  std::cout << "Stopping logger...\n";
  std::cout.flush();
  logger->stop();

  std::cout << "Calling scheduler stop...\n";
  std::cout.flush();
  scheduler->stop();

  std::cout << "Shutdown complete.\n";
  std::cout.flush();

  return 0;
}
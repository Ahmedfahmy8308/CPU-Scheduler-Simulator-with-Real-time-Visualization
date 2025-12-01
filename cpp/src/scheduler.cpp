#include "scheduler.h"

#include <algorithm>
#include <chrono>
#include <iomanip>
#include <sstream>
#include <stdexcept>

Scheduler::Scheduler(const std::string &name, int sim_unit)
    : scheduler_name(name), sim_unit_ms(sim_unit)
{
  if (sim_unit <= 0)
  {
    throw std::invalid_argument("Simulation unit must be positive");
  }
}

Scheduler::~Scheduler()
{
  stop();
}

void Scheduler::set_logger(std::shared_ptr<EventLogger> log)
{
  logger = std::move(log);
}

void Scheduler::add_process(ProcessPtr p)
{
  if (!p)
  {
    throw std::invalid_argument("Cannot add null process");
  }
  processes.push_back(std::move(p));
}

void Scheduler::run()
{
  std::lock_guard<std::mutex> lock(lifecycle_mutex);
  if (running.load())
  {
    return;
  }

  if (processes.empty())
  {
    throw std::runtime_error("No processes available to schedule");
  }

  ensure_workers_started();
  stop_requested.store(false);
  running.store(true);
  dispatcher_thread = std::thread(&Scheduler::dispatcher_entry, this);
}

void Scheduler::stop()
{
  stop_requested.store(true);
  shutdown_workers();

  if (dispatcher_thread.joinable())
  {
    dispatcher_thread.join();
  }

  running.store(false);
}

std::vector<Scheduler::ProcessPtr> Scheduler::get_processes() const
{
  return processes;
}

void Scheduler::dispatcher_entry()
{
  try
  {
    dispatch_loop();
  }
  catch (const std::exception &ex)
  {
    if (logger)
    {
      std::ostringstream oss;
      oss << "{\"time\":0,\"event\":\"error\",\"message\":\"" << ex.what()
          << "\",\"scheduler\":\"" << scheduler_name << "\"}";
      logger->log_event(oss.str());
    }
  }
  catch (...)
  {
    if (logger)
    {
      logger->log_event("{\"time\":0,\"event\":\"error\",\"message\":\"unknown\"}");
    }
  }

  shutdown_workers();
  running.store(false);
}

void Scheduler::log_start(const Process &process, int time)
{
  if (!logger)
  {
    return;
  }

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"start\""
      << ",\"pid\":" << process.id()
      << ",\"remaining\":" << process.remaining_time()
      << ",\"arrival\":" << process.arrival_time()
      << ",\"burst\":" << process.burst_time()
      << ",\"priority\":" << process.priority()
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::log_preempt(const Process &process, int time)
{
  if (!logger)
  {
    return;
  }

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"preempt\""
      << ",\"pid\":" << process.id()
      << ",\"remaining\":" << process.remaining_time()
      << ",\"arrival\":" << process.arrival_time()
      << ",\"burst\":" << process.burst_time()
      << ",\"priority\":" << process.priority()
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::log_resume(const Process &process, int time)
{
  if (!logger)
  {
    return;
  }

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"resume\""
      << ",\"pid\":" << process.id()
      << ",\"remaining\":" << process.remaining_time()
      << ",\"arrival\":" << process.arrival_time()
      << ",\"burst\":" << process.burst_time()
      << ",\"priority\":" << process.priority()
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::log_finish(const Process &process, int time)
{
  if (!logger)
  {
    return;
  }

  auto metrics = process.metrics();

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"finish\""
      << ",\"pid\":" << process.id()
      << ",\"remaining\":0"
      << ",\"arrival\":" << process.arrival_time()
      << ",\"burst\":" << process.burst_time()
      << ",\"priority\":" << process.priority()
      << ",\"response\":" << metrics.response_time
      << ",\"waiting\":" << metrics.waiting_time
      << ",\"turnaround\":" << (metrics.finish_time >= 0 ? metrics.finish_time - process.arrival_time() : -1)
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::log_tick(const Process &process, int time, int remaining)
{
  if (!logger)
  {
    return;
  }

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"tick\""
      << ",\"pid\":" << process.id()
      << ",\"remaining\":" << remaining
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::log_stats(int time, bool cpu_busy, int queue_len)
{
  if (!logger)
  {
    return;
  }

  std::ostringstream oss;
  oss << "{\"time\":" << time
      << ",\"event\":\"stats\""
      << ",\"cpu_busy\":" << (cpu_busy ? 1 : 0)
      << ",\"queue_len\":" << queue_len
      << ",\"scheduler\":\"" << scheduler_name << "\"}";
  logger->log_event(oss.str());
}

void Scheduler::sleep_for_ms(int duration_ms) const
{
  if (duration_ms <= 0)
  {
    return;
  }
  std::this_thread::sleep_for(std::chrono::milliseconds(duration_ms));
}

std::vector<Scheduler::ProcessPtr> Scheduler::sorted_by_arrival() const
{
  std::vector<ProcessPtr> sorted = processes;
  std::sort(sorted.begin(), sorted.end(), [](const ProcessPtr &lhs, const ProcessPtr &rhs)
            {
    if (lhs->arrival_time() == rhs->arrival_time())
    {
      return lhs->id() < rhs->id();
    }
    return lhs->arrival_time() < rhs->arrival_time(); });
  return sorted;
}

void Scheduler::ensure_workers_started()
{
  for (auto &process : processes)
  {
    process->start_worker(sim_unit_ms);
  }
}

void Scheduler::shutdown_workers()
{
  for (auto &process : processes)
  {
    process->request_shutdown();
  }
}

Process::RunOutcome Scheduler::run_single_slice(const ProcessPtr &process, int &current_time_ms, int slice_ms)
{
  if (!process)
  {
    throw std::invalid_argument("Cannot run null process");
  }

  // Execute the slice
  auto outcome = process->run_for(slice_ms, current_time_ms);

  if (outcome.terminated)
  {
    return outcome;
  }

  // Update simulation time
  current_time_ms += outcome.executed_ms;

  // Log tick for visualization
  if (outcome.executed_ms > 0)
  {
    log_tick(*process, current_time_ms, process->remaining_time());
  }

  // Log completion
  if (outcome.finished)
  {
    log_finish(*process, current_time_ms);
  }

  return outcome;
}

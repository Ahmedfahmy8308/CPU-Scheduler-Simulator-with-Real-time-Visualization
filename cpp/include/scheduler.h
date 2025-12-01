#ifndef SCHEDULER_H
#define SCHEDULER_H

#include "process_sim.h"
#include "logger.h"
#include <atomic>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

/**
 * Abstract base class for all CPU schedulers.
 * Derived classes implement specific scheduling algorithms by providing
 * a dispatcher loop that selects which process runs next.
 *
 * Thread Safety:
 * - Processes vector is read-only after run() is called
 * - All schedulers must manage ready queues locally with proper locking
 * - Logger is thread-safe
 * - Lifecycle operations protected by mutex
 */
class Scheduler
{
public:
  using ProcessPtr = std::shared_ptr<Process>;

  Scheduler(const std::string &name, int sim_unit = 5);
  virtual ~Scheduler();

  // Lifecycle operations
  void set_logger(std::shared_ptr<EventLogger> log);
  virtual void add_process(ProcessPtr p);
  void run();
  virtual void stop();

  bool is_running() const { return running.load(); }
  std::vector<ProcessPtr> get_processes() const;

protected:
  const std::string scheduler_name;
  const int sim_unit_ms;

  std::vector<ProcessPtr> processes;
  std::shared_ptr<EventLogger> logger;

  std::atomic<bool> running{false};
  std::atomic<bool> stop_requested{false};

  // Pure virtual: derived classes implement scheduling logic
  virtual void dispatch_loop() = 0;

  // Logging helpers
  void log_start(const Process &process, int time);
  void log_preempt(const Process &process, int time);
  void log_resume(const Process &process, int time);
  void log_finish(const Process &process, int time);
  void log_tick(const Process &process, int time, int remaining);
  void log_stats(int time, bool cpu_busy, int queue_len);

  // Utility functions
  bool should_stop() const { return stop_requested.load(); }
  void sleep_for_ms(int duration_ms) const;
  std::vector<ProcessPtr> sorted_by_arrival() const;

  // Worker management
  void ensure_workers_started();
  void shutdown_workers();

  /**
   * Execute a process for one time slice.
   * Handles timing, logging, and state transitions.
   *
   * @param process The process to execute
   * @param current_time_ms Reference to current simulation time (updated)
   * @param slice_ms Maximum time for this slice
   * @return RunOutcome with execution details
   */
  Process::RunOutcome run_single_slice(const ProcessPtr &process, int &current_time_ms, int slice_ms);

private:
  std::thread dispatcher_thread;
  mutable std::mutex lifecycle_mutex;

  void dispatcher_entry();
};

#endif // SCHEDULER_H

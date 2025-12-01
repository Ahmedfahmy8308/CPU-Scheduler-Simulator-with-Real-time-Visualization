#ifndef PROCESS_SIM_H
#define PROCESS_SIM_H

#include <mutex>
#include <condition_variable>
#include <thread>
#include <atomic>
#include <stdexcept>

/**
 * Process represents a simulated task scheduled by the dispatcher.
 * Each process owns a worker thread responsible for consuming CPU time
 * in discrete simulation units when instructed by the scheduler.
 *
 * Thread Safety:
 * - All mutable state protected by mutex_
 * - Worker thread lifecycle fully managed
 * - Safe shutdown guarantees no dangling threads
 */
class Process
{
public:
  enum class State
  {
    New,
    Ready,
    Running,
    Finished,
    Terminated
  };

  struct Metrics
  {
    int start_time = -1;
    int finish_time = -1;
    int response_time = -1;
    int waiting_time = -1;
    int turnaround_time = -1;
  };

  struct RunOutcome
  {
    int executed_ms = 0;     // How many milliseconds were executed during the slice
    bool finished = false;   // True when the process reached completion
    bool terminated = false; // True if execution stopped due to scheduler shutdown
  };

  static constexpr int kRunToCompletion = -1;

  Process(int id, int arrival_ms, int burst_ms, int priority);
  ~Process();

  // Non-copyable, non-movable (owns thread)
  Process(const Process &) = delete;
  Process &operator=(const Process &) = delete;
  Process(Process &&) = delete;
  Process &operator=(Process &&) = delete;

  // Immutable attributes (thread-safe)
  int id() const noexcept { return id_; }
  int arrival_time() const noexcept { return arrival_time_; }
  int burst_time() const noexcept { return burst_time_; }
  int priority() const noexcept { return priority_; }

  // Lifecycle management -------------------------------------------------
  void start_worker(int simulation_unit_ms);
  void request_shutdown();
  bool is_worker_joinable() const;

  // Scheduling operations -------------------------------------------------
  /**
   * Execute this process for up to requested_ms milliseconds.
   * @param requested_ms Maximum time to run (-1 = run to completion)
   * @param dispatch_time_ms Current simulation time for metrics
   * @return Outcome with actual executed time and completion status
   */
  RunOutcome run_for(int requested_ms, int dispatch_time_ms);

  // State/metrics queries (all thread-safe) ------------------------------
  bool has_started() const;
  bool is_finished() const;
  State state() const;
  int remaining_time() const;
  Metrics metrics() const;

private:
  void worker_loop() noexcept;
  void set_state_unsafe(State new_state);

  // Immutable core attributes
  const int id_;
  const int arrival_time_;
  const int burst_time_;
  const int priority_;

  // Synchronization primitives
  mutable std::mutex mutex_;
  std::condition_variable cv_;
  std::thread worker_;

  // Simulation parameters
  int sim_unit_ms_ = 0;
  bool worker_started_ = false;

  // Scheduler control flags (protected by mutex_)
  bool terminate_requested_ = false;
  bool run_requested_ = false;
  bool slice_completed_ = false;
  int requested_run_ms_ = 0;

  // Execution state (protected by mutex_)
  int remaining_time_ms_ = 0;
  int last_slice_executed_ms_ = 0;
  bool started_ = false;

  // Metrics (protected by mutex_)
  int start_time_ = -1;
  int finish_time_ = -1;
  int response_time_ = -1;

  State state_ = State::New;
};

#endif // PROCESS_SIM_H

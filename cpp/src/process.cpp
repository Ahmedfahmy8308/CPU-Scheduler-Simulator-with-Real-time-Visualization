#include "process_sim.h"
#include <algorithm>
#include <chrono>
#include <mutex>
#include <thread>
#include <condition_variable>
#include <stdexcept>

Process::Process(int id, int arrival_ms, int burst_ms, int priority)
    : id_(id),
      arrival_time_(arrival_ms),
      burst_time_(burst_ms),
      priority_(priority),
      remaining_time_ms_(burst_ms)
{
  if (burst_ms <= 0)
  {
    throw std::invalid_argument("Burst time must be positive");
  }
}

Process::~Process()
{
  request_shutdown();

  if (worker_.joinable())
  {
    worker_.join();
  }
}

// ============================================================================
// Lifecycle Management
// ============================================================================

void Process::start_worker(int simulation_unit_ms)
{
  std::lock_guard<std::mutex> lock(mutex_);

  if (worker_started_)
  {
    return; // Already started
  }

  if (simulation_unit_ms <= 0)
  {
    throw std::invalid_argument("Simulation unit must be positive");
  }

  sim_unit_ms_ = simulation_unit_ms;
  worker_started_ = true;
  worker_ = std::thread(&Process::worker_loop, this);
}

void Process::request_shutdown()
{
  {
    std::lock_guard<std::mutex> lock(mutex_);
    terminate_requested_ = true;
    run_requested_ = false;
  }
  cv_.notify_all();
}

bool Process::is_worker_joinable() const
{
  return worker_.joinable();
}

// ============================================================================
// Scheduling Operations
// ============================================================================

Process::RunOutcome Process::run_for(int requested_ms, int dispatch_time_ms)
{
  RunOutcome outcome;

  {
    std::lock_guard<std::mutex> lock(mutex_);

    // Check termination
    if (terminate_requested_ || state_ == State::Terminated)
    {
      outcome.terminated = true;
      return outcome;
    }

    // Check if already finished
    if (state_ == State::Finished)
    {
      outcome.finished = true;
      return outcome;
    }

    // Record start time on first execution
    if (!started_)
    {
      started_ = true;
      start_time_ = dispatch_time_ms;
      response_time_ = dispatch_time_ms - arrival_time_;
      set_state_unsafe(State::Ready);
    }

    // Set up the run request
    requested_run_ms_ = requested_ms;
    slice_completed_ = false;
    last_slice_executed_ms_ = 0;
    run_requested_ = true;
    set_state_unsafe(State::Running);
  }

  // Wake up worker
  cv_.notify_one();

  // Wait for worker to complete the slice
  {
    std::unique_lock<std::mutex> lock(mutex_);
    cv_.wait(lock, [this]()
             { return slice_completed_ || terminate_requested_ || state_ == State::Finished; });

    outcome.executed_ms = last_slice_executed_ms_;
    outcome.finished = (state_ == State::Finished);
    outcome.terminated = terminate_requested_;

    if (state_ == State::Running && !outcome.finished && !outcome.terminated)
    {
      set_state_unsafe(State::Ready);
    }
  }

  return outcome;
}

// ============================================================================
// State Queries (All Thread-Safe)
// ============================================================================

bool Process::has_started() const
{
  std::lock_guard<std::mutex> lock(mutex_);
  return started_;
}

bool Process::is_finished() const
{
  std::lock_guard<std::mutex> lock(mutex_);
  return state_ == State::Finished;
}

Process::State Process::state() const
{
  std::lock_guard<std::mutex> lock(mutex_);
  return state_;
}

int Process::remaining_time() const
{
  std::lock_guard<std::mutex> lock(mutex_);
  return remaining_time_ms_;
}

Process::Metrics Process::metrics() const
{
  std::lock_guard<std::mutex> lock(mutex_);

  Metrics m;
  m.start_time = start_time_;
  m.finish_time = finish_time_;
  m.response_time = response_time_;

  if (finish_time_ >= 0)
  {
    m.turnaround_time = finish_time_ - arrival_time_;
    m.waiting_time = m.turnaround_time - burst_time_;
  }
  else
  {
    m.turnaround_time = -1;
    m.waiting_time = -1;
  }

  return m;
}

// ============================================================================
// Worker Thread Implementation
// ============================================================================

void Process::worker_loop() noexcept
{
  try
  {
    while (true)
    {
      std::unique_lock<std::mutex> lock(mutex_);

      // Wait for run request or termination
      cv_.wait(lock, [this]()
               { return run_requested_ || terminate_requested_; });

      if (terminate_requested_)
      {
        set_state_unsafe(State::Terminated);
        break;
      }

      if (!run_requested_)
      {
        continue;
      }

      // Execute the slice
      const int budget_ms = (requested_run_ms_ <= 0)
                                ? remaining_time_ms_
                                : std::min(requested_run_ms_, remaining_time_ms_);

      int executed_ms = 0;

      while (executed_ms < budget_ms && !terminate_requested_)
      {
        const int chunk_ms = std::min(sim_unit_ms_, budget_ms - executed_ms);

        lock.unlock();
        std::this_thread::sleep_for(std::chrono::milliseconds(chunk_ms));
        lock.lock();

        if (terminate_requested_)
        {
          break;
        }

        remaining_time_ms_ -= chunk_ms;
        executed_ms += chunk_ms;

        if (remaining_time_ms_ <= 0)
        {
          remaining_time_ms_ = 0;
          set_state_unsafe(State::Finished);
          break;
        }
      }

      last_slice_executed_ms_ = executed_ms;
      run_requested_ = false;
      slice_completed_ = true;

      lock.unlock();
      cv_.notify_one();
    }
  }
  catch (...)
  {
    // Prevent exception from escaping thread
    std::lock_guard<std::mutex> lock(mutex_);
    set_state_unsafe(State::Terminated);
    terminate_requested_ = true;
  }
}

void Process::set_state_unsafe(State new_state)
{
  // Must be called with mutex_ locked
  if (state_ == State::Finished && new_state == State::Finished)
  {
    // Record finish time only once
    if (finish_time_ < 0)
    {
      finish_time_ = start_time_ + burst_time_;
    }
  }

  state_ = new_state;
}

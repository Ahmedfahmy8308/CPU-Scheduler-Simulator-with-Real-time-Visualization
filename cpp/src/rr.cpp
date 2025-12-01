#include "rr.h"
#include <algorithm>
#include <queue>
#include <stdexcept>
#include <vector>

RoundRobinScheduler::RoundRobinScheduler(int quantum, int sim_unit)
    : Scheduler("RoundRobin", sim_unit), time_quantum(quantum)
{
  if (quantum <= 0)
  {
    throw std::invalid_argument("Time quantum must be positive");
  }
}

void RoundRobinScheduler::dispatch_loop()
{
  auto ordered = sorted_by_arrival();
  std::queue<ProcessPtr> ready;

  std::size_t next_index = 0;
  const std::size_t total = ordered.size();
  int current_time = 0;
  int completed = 0;
  ProcessPtr current;

  const int slice_budget_ms = time_quantum * sim_unit_ms;

  auto enqueue_arrivals = [&](int up_to_time)
  {
    while (next_index < total && ordered[next_index]->arrival_time() <= up_to_time)
    {
      ready.push(ordered[next_index]);
      next_index++;
    }
  };

  while (completed < static_cast<int>(total) && !should_stop())
  {
    enqueue_arrivals(current_time);

    // Select next process if none running
    if (!current)
    {
      if (ready.empty())
      {
        if (next_index >= total)
        {
          break;
        }

        const int next_arrival = ordered[next_index]->arrival_time();
        log_stats(current_time, false, 0);
        sleep_for_ms(next_arrival - current_time);
        current_time = next_arrival;

        if (should_stop())
        {
          break;
        }

        enqueue_arrivals(current_time);

        if (ready.empty())
        {
          continue;
        }
      }

      current = ready.front();
      ready.pop();

      if (!current->has_started())
      {
        log_start(*current, current_time);
      }
      else
      {
        log_resume(*current, current_time);
      }
    }

    // Execute for quantum duration
    int consumed = 0;
    bool finished = false;

    while (consumed < slice_budget_ms && current && !should_stop())
    {
      auto outcome = run_single_slice(current, current_time, sim_unit_ms);

      if (outcome.terminated)
      {
        return;
      }

      consumed += outcome.executed_ms;
      enqueue_arrivals(current_time);

      if (outcome.finished)
      {
        current.reset();
        completed++;
        finished = true;
        break;
      }
    }

    if (!current)
    {
      log_stats(current_time, false, static_cast<int>(ready.size()));
      continue;
    }

    // Preempt if quantum expired
    if (!finished)
    {
      log_preempt(*current, current_time);
      ready.push(current);
      current.reset();
    }

    log_stats(current_time, false, static_cast<int>(ready.size()));
  }
}

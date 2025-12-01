#include "priority.h"
#include <algorithm>
#include <vector>

PriorityScheduler::PriorityScheduler(int sim_unit) : Scheduler("Priority", sim_unit) {}

void PriorityScheduler::dispatch_loop()
{
  auto ordered = sorted_by_arrival();
  std::vector<ProcessPtr> ready;

  std::size_t next_index = 0;
  const std::size_t total = ordered.size();
  int current_time = 0;
  int completed = 0;
  ProcessPtr current;

  auto select_highest_priority = [&ready]() -> std::vector<ProcessPtr>::iterator
  {
    return std::min_element(ready.begin(), ready.end(),
                            [](const ProcessPtr &lhs, const ProcessPtr &rhs)
                            {
                              if (lhs->priority() == rhs->priority())
                              {
                                if (lhs->arrival_time() == rhs->arrival_time())
                                {
                                  return lhs->id() < rhs->id();
                                }
                                return lhs->arrival_time() < rhs->arrival_time();
                              }
                              return lhs->priority() < rhs->priority();
                            });
  };

  while (completed < static_cast<int>(total) && !should_stop())
  {
    // Enqueue newly arrived processes
    while (next_index < total && ordered[next_index]->arrival_time() <= current_time)
    {
      ready.push_back(ordered[next_index]);
      next_index++;
    }

    ProcessPtr previous = current;

    // Check for preemption by higher priority process
    if (current && !ready.empty())
    {
      auto candidate_it = select_highest_priority();
      if (candidate_it != ready.end() &&
          (*candidate_it)->priority() < current->priority())
      {
        log_preempt(*current, current_time);
        ProcessPtr new_current = *candidate_it;
        ready.erase(candidate_it);
        ready.push_back(current);
        current = new_current;
      }
    }

    // Select process if none running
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
        continue;
      }

      auto best_it = select_highest_priority();
      current = *best_it;
      ready.erase(best_it);
    }

    if (!current)
    {
      continue;
    }

    // Log state transition
    if (current != previous)
    {
      if (!current->has_started())
      {
        log_start(*current, current_time);
      }
      else
      {
        log_resume(*current, current_time);
      }
    }

    // Execute one slice
    auto outcome = run_single_slice(current, current_time, sim_unit_ms);

    if (outcome.terminated)
    {
      return;
    }

    if (outcome.finished)
    {
      current.reset();
      completed++;
    }

    log_stats(current_time, current != nullptr, static_cast<int>(ready.size()));
  }
}
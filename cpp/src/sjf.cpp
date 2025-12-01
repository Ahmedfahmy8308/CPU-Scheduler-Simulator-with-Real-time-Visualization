#include "sjf.h"
#include <algorithm>
#include <vector>

SJFScheduler::SJFScheduler(int sim_unit) : Scheduler("SJF", sim_unit) {}

void SJFScheduler::dispatch_loop()
{
  auto ordered = sorted_by_arrival();
  std::vector<ProcessPtr> ready;

  std::size_t next_index = 0;
  const std::size_t total = ordered.size();
  int current_time = 0;
  int completed = 0;

  while (completed < static_cast<int>(total) && !should_stop())
  {
    // Enqueue all arrived processes
    while (next_index < total && ordered[next_index]->arrival_time() <= current_time)
    {
      ready.push_back(ordered[next_index]);
      next_index++;
    }

    // Handle idle time
    if (ready.empty())
    {
      if (next_index >= total)
      {
        break;
      }

      const int idle_until = ordered[next_index]->arrival_time();
      log_stats(current_time, false, 0);
      sleep_for_ms(idle_until - current_time);
      current_time = idle_until;

      if (should_stop())
      {
        break;
      }
      continue;
    }

    // Select shortest job (tie-break by arrival time, then ID)
    auto shortest_it = std::min_element(ready.begin(), ready.end(),
                                        [](const ProcessPtr &lhs, const ProcessPtr &rhs)
                                        {
                                          if (lhs->burst_time() == rhs->burst_time())
                                          {
                                            if (lhs->arrival_time() == rhs->arrival_time())
                                            {
                                              return lhs->id() < rhs->id();
                                            }
                                            return lhs->arrival_time() < rhs->arrival_time();
                                          }
                                          return lhs->burst_time() < rhs->burst_time();
                                        });

    ProcessPtr process = *shortest_it;
    ready.erase(shortest_it);

    if (!process->has_started())
    {
      log_start(*process, current_time);
    }

    // Run to completion (non-preemptive)
    while (!process->is_finished() && !should_stop())
    {
      auto outcome = run_single_slice(process, current_time, sim_unit_ms);

      if (outcome.terminated)
      {
        return;
      }

      if (outcome.finished)
      {
        break;
      }
    }

    completed++;
    log_stats(current_time, false, static_cast<int>(ready.size()));
  }
}

#include "fcfs.h"
#include <algorithm>

FCFSScheduler::FCFSScheduler(int sim_unit) : Scheduler("FCFS", sim_unit) {}

void FCFSScheduler::dispatch_loop()
{
  auto ordered = sorted_by_arrival();
  int current_time = 0;

  for (const auto &process : ordered)
  {
    if (should_stop())
    {
      break;
    }

    // Wait for process arrival
    if (process->arrival_time() > current_time)
    {
      const int idle_time = process->arrival_time() - current_time;
      log_stats(current_time, false, 0);
      sleep_for_ms(idle_time);
      current_time += idle_time;

      if (should_stop())
      {
        break;
      }
    }

    // Log first execution
    if (!process->has_started())
    {
      log_start(*process, current_time);
    }

    // Run process to completion (non-preemptive)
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

    log_stats(current_time, false, 0);
  }
}

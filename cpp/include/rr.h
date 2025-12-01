#ifndef RR_H
#define RR_H

#include "scheduler.h"
#include <queue>

/**
 * Round Robin Scheduler
 * Preemptive: each process runs for a time quantum (default 3 units), then rotates
 */
class RoundRobinScheduler : public Scheduler
{
public:
  RoundRobinScheduler(int quantum = 3, int sim_unit = 5);
  ~RoundRobinScheduler() override = default;

protected:
  void dispatch_loop() override;

private:
  int time_quantum; // in simulation time units
};

#endif // RR_H

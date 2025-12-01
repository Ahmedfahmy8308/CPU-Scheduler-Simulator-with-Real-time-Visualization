#ifndef PRIORITY_H
#define PRIORITY_H

#include "scheduler.h"

/**
 * Preemptive Priority Scheduler
 * Preempts current process if higher priority process arrives
 * Lower priority value = higher priority
 */
class PriorityScheduler : public Scheduler
{
public:
  PriorityScheduler(int sim_unit = 5);
  ~PriorityScheduler() override = default;

protected:
  void dispatch_loop() override;
};

#endif // PRIORITY_H

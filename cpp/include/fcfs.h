#ifndef FCFS_H
#define FCFS_H

#include "scheduler.h"
#include <algorithm>

/**
 * First-Come First-Served (FCFS) Scheduler
 * Non-preemptive: processes run to completion in arrival order
 */
class FCFSScheduler : public Scheduler
{
public:
  FCFSScheduler(int sim_unit = 5);
  ~FCFSScheduler() override = default;

protected:
  void dispatch_loop() override;
};

#endif // FCFS_H

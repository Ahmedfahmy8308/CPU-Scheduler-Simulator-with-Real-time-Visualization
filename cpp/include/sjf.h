#ifndef SJF_H
#define SJF_H

#include "scheduler.h"

/**
 * Shortest Job First (SJF) Scheduler
 * Non-preemptive: selects process with shortest burst time when CPU is free
 */
class SJFScheduler : public Scheduler
{
public:
  SJFScheduler(int sim_unit = 5);
  ~SJFScheduler() override = default;

protected:
  void dispatch_loop() override;
};

#endif // SJF_H

#ifndef SRTF_H
#define SRTF_H

#include "scheduler.h"

/**
 * Shortest Remaining Time First (SRTF) Scheduler
 * Preemptive SJF: preempts current process if new arrival has shorter remaining time
 */
class SRTFScheduler : public Scheduler
{
public:
  SRTFScheduler(int sim_unit = 5);
  ~SRTFScheduler() override = default;

protected:
  void dispatch_loop() override;
};

#endif // SRTF_H

# superlite build report

projection: fixed forecast saved at lint 2026-12-13T10:49:15 (plan edited since); partial forecast: 2 of 19 tasks (only those compared; wall-clock and agents not compared)

                         Projected    Actual  Delta
wall-clock (min)               n/a      51.9  n/a
agent cost (USD, +rework)      0.80      0.75  -0.05 (-6%)
task-minutes                   5.9       8.0  +2.1 (+35%)
agents                         n/a        20  n/a
cost split: agents $6.81, rework $0.00, coordinator $16.91 (131 turns, context median 262.3k, peak 361.6k, 1 compaction, largest 368.6k tokens; session $21.74), coordinator per task $0.89 (target $1.00), total $23.73
concurrency: peak 6 at once (projected 1); critical path actual T1 T2 T3 T4 T7 T10 T11 T12 T14 T15 T16; projected T1 > T2 (5.9 min)
model mix: opus 1 tasks $1.28, sonnet 18 tasks $5.54, coordinator fable $16.91
quality: tests 290 passed, 0 failed; first-time pass 12/19 (63%); rework dispatches 0; open incidents 10

task  model      pred  actual  delta             cost
T2    sonnet      4.1     6.9  +2.8 (+67%)     $0.402  first-time miss
T1    sonnet      1.8     1.2  -0.7 (-36%)     $0.348
T10   sonnet      n/a     1.0  n/a             $0.389  first-time miss
T11   sonnet      n/a     0.8  n/a             $0.217
T12   sonnet      n/a     0.7  n/a             $0.306  first-time miss
(+14 smaller misses; `sl report --json` lists all)

takeaway: partial forecast 2 of 19; cost 6% under; biggest miss T2; biggest cost miss T2 (-$0.19)

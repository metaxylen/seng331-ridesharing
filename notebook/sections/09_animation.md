## 9. Animation (bonus)

The animation replays the first 60 simulated minutes of the base-case replication 0. The model logs every request, assignment, pickup, drop-off and abandonment with its time and position (`record_events=True`); `ridesim.animation` replays this log, it does not run its own simulation, so what you see is the same run whose numbers section 6 reports.

How to read it: the city zone is the unit square. **Green dots** are free drivers, **orange dots** are drivers driving to a pickup, **blue dots** are drivers with a rider on board; they move in a straight line to the rider and to the destination. **Red crosses** are riders waiting in the queue, **hollow orange circles** are riders who have been assigned a driver and wait for the pickup, and a cross that fades out (grey in the legend) is a rider who abandoned. The title shows the clock and the counters (waiting, busy drivers, served, abandoned). At the start all drivers are free; after about 15 minutes they are all busy and the first riders start to wait.

The animation (Figure 18) is embedded once, as a GIF image (it plays by itself). The same file is saved as `figures/animation_base.gif` in the repository; an interactive HTML player is not embedded because it would make the notebook several megabytes larger.

The second GIF (Figure 19) shows the same first hour twice, side by side: **random dispatch on the left, nearest dispatch on the right**. Both halves are replication 0 with the same seed, and the model draws every rider's arrival time, origin, destination and patience when the request arrives (CRN, decision D-12), so the same riders appear in both halves; the cell checks that every request has the same arrival time and origin in both runs and prints `True`. The only difference is which free driver gets the request. Watch the orange dots: under random dispatch drivers cross the whole city to reach a rider, so they stay busy longer, more riders wait (red crosses) and more of them give up. This is the effect measured in section 8.3, made visible. The file is `figures/animation_policy_compare.gif`.

<!-- cells: 09_animation -->

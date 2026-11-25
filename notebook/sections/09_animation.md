## 9. Animation (bonus)

The animation replays the first 60 simulated minutes of the base-case replication 0. The model logs every request, assignment, pickup, drop-off and abandonment with its time and position (`record_events=True`); `ridesim.animation` replays this log, it does not run its own simulation, so what you see is exactly what the numbers in section 6 come from.

How to read it: the city zone is the unit square. **Green dots** are free drivers, **orange dots** are drivers driving to a pickup, **blue dots** are drivers with a rider on board; they move in a straight line to the rider and to the destination. **Red crosses** are riders waiting in the queue, **hollow orange circles** are riders who have been assigned a driver and wait for the pickup, and a grey cross that fades out is a rider who abandoned. The title shows the clock and the counters (waiting, busy drivers, served, abandoned). At the start all drivers are free; within a few minutes they are all busy and the first riders start to wait.

The animation is embedded once, as a GIF image (it plays by itself). The same file is saved as `figures/animation_base.gif` in the repository; an interactive HTML player is not embedded because it would make the notebook several megabytes larger.

<!-- cells: 09_animation -->

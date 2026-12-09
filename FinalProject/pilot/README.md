# First pilot shift

RheinWerk Components needs 600 accepted aluminium housings per 450-minute shift. This synthetic pilot gives Maya, the production supervisor, a worked example of how to check the shortfall and find where work accumulated.

Run these commands from the portfolio root with Python 3.14. Choose a fresh directory for a new generation run.

```powershell
python FinalProject/pilot/pilot.py generate "$env:TEMP/rheinwerk-pilot-demo" --seed 42
python FinalProject/pilot/pilot.py load "$env:TEMP/rheinwerk-pilot-demo" "$env:TEMP/rheinwerk-pilot-demo/pilot.db"
python FinalProject/pilot/pilot.py report "$env:TEMP/rheinwerk-pilot-demo/pilot.db"
```

The generator releases one housing every 45 seconds. Each station processes one part at a time in arrival order. Machining takes 62–78 seconds per part before stops and has two simulated fixture adjustments. The width specification is 50.00 ± 0.10 mm, with both limits included. A part counts toward the target when its width passes and it finishes packing by the shift cutoff.

The five CSV files contain the shift settings, part releases, station operations, stops, and measured widths. Timestamps are seconds from shift start. Empty operation fields preserve parts waiting to start or still being processed at cutoff. The report's average wait includes elapsed waiting for parts still queued at cutoff. SQLite calculates the inspection result from the measured width. The loader accepts an identical replay and refuses to replace a different pilot in an existing database.

Seed 42 produced **313 accepted parts**, **59 rejected at inspection**, and **228 unfinished**. At cutoff, **226 were waiting at machining**, one was in machining, and one was in packing. These figures describe the simulated pilot. Its cycle times and stops are inputs, so the queue demonstrates that the report exposes the bottleneck built into the model. [SQL schema](schema.sql) · [Executable script](pilot.py).

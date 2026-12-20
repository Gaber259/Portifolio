# Pilot shift and product testing

RheinWerk Components needs 600 accepted aluminium housings per 450-minute shift. This synthetic pilot gives Maya, the production supervisor, a worked example of how to check the shortfall and find where work accumulated.

Run these commands from the portfolio root with Python 3.14. If `python` is unavailable in PowerShell, set `$python` to the full path of a working Python executable.

```powershell
$python = 'python'
$pilot = Join-Path $env:TEMP ('rheinwerk-demo-' + [guid]::NewGuid().ToString('N'))
& $python FinalProject/pilot/pilot.py generate "$pilot" --seed 42
& $python FinalProject/pilot/pilot.py load "$pilot" "$pilot/pilot.db"
& $python FinalProject/pilot/pilot.py report "$pilot/pilot.db"
& $python FinalProject/pilot/pilot.py trace "$pilot/pilot.db" proto-02
& $python FinalProject/pilot/pilot.py trace "$pilot/pilot.db" pilot-0001
```

The generator releases one housing every 45 seconds. Each station processes one part at a time in arrival order. Machining takes 62–78 seconds per part before stops and has two simulated fixture adjustments. A part counts toward the target after passing the required tests and finishing packing by the shift cutoff.

The CSV files record shift settings, part releases, operations, stops, product revisions, test specifications, specimens, and measurements. Pilot timestamps are seconds from shift start. Prototype measurement timestamps are relative to each specimen's test run. Empty operation fields preserve parts waiting or in progress at cutoff. The report's average wait includes elapsed waiting for parts still queued at cutoff. The loader accepts an identical replay. Use a fresh database filename for a different pilot or format.

## Step 2 — test requirements and traceability

The test limits belong to revision `housing-A`. Width must be **49,900 to 50,100 µm** and fit clearance must be **80 to 160 µm**, inclusive. These are fictional specifications. SQLite joins each measurement to the matching revision and test, then returns **fail** if any required test fails, **pending** if a required reading is missing and none has failed, or **pass** if all required tests pass.

| What to trace | What it shows |
| --- | --- |
| `proto-01` | Both readings pass at the inclusive limits. |
| `proto-02` | Width passes, but the measured clearance of 171 µm fails. |
| `proto-03` | Width passes and the fit measurement is pending. |
| `pilot-0001` | The report traces an actual simulated production record through inspection, where the fit reading fails. |
| `pilot-0600` | The part is still waiting at machining and both tests are pending. |

With seed 42, the **width-and-fit pilot** produced **293 accepted, 79 rejected, and 228 unfinished**. There were **226 parts waiting at machining**, one in machining, and one in packing at cutoff. Prototype measurements are kept outside the production counts. The earlier **width-only pilot** produced **313 accepted, 59 rejected, and 228 unfinished**. The different acceptance rule accounts for the change. Both report formats remain readable.

[Production schema](schema.sql) · [Product testing schema and views](quality.sql) · [Executable script](pilot.py)

## Step 3 · Station SQL and index test

Run the pilot report with an explicit shift and then run the benchmark:

```powershell
& $python FinalProject/pilot/pilot.py report "$pilot/pilot.db" --shift pilot-01
& $python -X utf8 FinalProject/pilot/benchmark.py
```

The shift ID is bound as a SQL parameter. The station table shows completed work, work in progress, queued parts, average wait, and downtime. The benchmark runs the same station query against two copies of a larger synthetic history and checks the result of every indexed run. [Query, plans, and timings](benchmark-results.md).

## Step 4 · Integrity and improvement actions

Run the demo from the portfolio root. It creates its own temporary data and prints the checks in the order you can present them:

```powershell
& $python FinalProject/pilot/verify_integrity.py
```

The demo loads the same CSVs twice and compares the stored contents. It then imports two damaged copies separately. One operation refers to an unknown part ID and another finishes before it starts. SQLite rejects each batch and rolls back earlier rows in that import.

To track an action in the pilot database you already loaded, run:

```powershell
& $python FinalProject/pilot/actions.py create "$pilot/pilot.db" fixture-check pilot-01 machining Maintenance 'Trial a better fixture'
& $python FinalProject/pilot/actions.py status "$pilot/pilot.db" fixture-check assigned
& $python FinalProject/pilot/actions.py status "$pilot/pilot.db" fixture-check in_progress
& $python FinalProject/pilot/actions.py history "$pilot/pilot.db" fixture-check
```

Use a new action ID when creating another action in the same database. The allowed sequence is **reported → assigned → in_progress → completed → reviewed**. A trigger rejects skipped stages. A second trigger writes the old status, new status, and UTC timestamp for each successful change. The demo verifies that a rejected change and a repeat of the current status add no audit entries. The status tracks the action workflow. The production comparison will measure the effect of the fixture change separately.

[Action tables and triggers](actions.sql) · [Integrity demo](verify_integrity.py).

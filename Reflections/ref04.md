# Reflection 4 — Keeping unreliable data out

## Take-away

My main takeaway is that important rules should be enforced where the data is stored. A Python program can validate a reading, but another program or a direct SQL command might skip those checks. Keys, required fields, foreign keys, and domain checks give the database a way to refuse invalid input regardless of which writer sends it.

I also want to remember that a constraint only guarantees the rule it actually expresses. A value inside the allowed range can still be wrong, and a correctly calculated generated column can still have the wrong physical unit. Good validation starts with a clear definition of what the data means.

## What was good?

The before-and-after acceptance test makes the benefit of constraints easy to see. The unconstrained table accepts values such as `hot` and 9000 without complaining, while the constrained version gives an error that identifies the rejected rule. The generated value also provides a simple way to check that a calculation is being applied consistently.

The replay example is useful for understanding a real gateway problem. A repeated CSV keeps six readings instead of producing duplicates, and a failed batch rolls back its earlier changes. That is a stronger check than looking only at whether the script finishes successfully.

## What was difficult?

The most challenging distinction is between preventing duplicate rows and preventing repeated side effects. UPSERT keeps the reading count stable, but its UPDATE path still runs an update trigger. An unchanged replay can therefore add an audit entry unless the trigger checks whether the value really changed.

The alarm needs the same care. An INSERT-only trigger misses a corrected reading that crosses the threshold through an UPDATE. The separate improvement script makes that difference clear without hiding how the original example behaves.

## Exploration and show stoppers

The trigger-timing experiment is a useful reminder that AFTER does not mean after the transaction commits. The row is visible inside an AFTER trigger, but a later failure or rollback still removes the row and its related trigger effects. Both BEFORE and AFTER can reject a statement explicitly.

I would next explore metric-specific ranges and consistent units. The course's `energy_j` name is a good example: temperature multiplied by time is not energy. I would also decide whether the alarm table should hold historical events or the machine's current alarm state before adding more trigger rules.

## Interaction with peers and instructors

For the next pod discussion, I want to compare which invalid inputs each schema accepts and why. CHECK with NULL and numeric strings in STRICT tables are good examples because the outcome is less obvious than the rule's name suggests. I would also bring the replay example and ask whether unchanged readings should produce audit events.

## How did you verify AI suggestions?

The checks use concrete inputs that should pass and fail, and save the exact errors. They include a missing sensor, duplicate keys, impossible values, missing required fields, and values at the range boundaries. Replaying the CSV compares stored IDs and values as well as row counts, and an invalid batch tests whether earlier changes are rolled back.

The trigger checks examine the actual alarm and audit rows, including no-op updates and threshold crossings. The access-control tests attempt a write rather than assuming that a read-only setting works. The benchmark repeats the same 10,000-row batch under matching conditions, so its cost comparison is supported by measurements rather than a guess.

## Help and extra work

The course examples and SQLite documentation are useful references for separating type rules, relationships, and trigger behavior. Keeping the SQL and raw results beside the explanations makes it easier to revisit an error and understand why it happened.

The optional work compares BEFORE and AFTER timing and adds guards for the gaps in the baseline triggers. My preference is to use simple constraints whenever they express the rule clearly, then use triggers for the rules that need related data or automatic side effects. Each extra trigger should have a clear purpose and a test showing both its benefit and its cost.

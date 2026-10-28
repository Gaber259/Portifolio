# Module 2 — Task 4: Model inheritance and prove it

Prepared with AI assistance; the executable checks and their actual results are linked below.

## Intended EER model

Machine is the supertype. CNCMill and InjectionMolder are subtypes that inherit machine_id, serial_no, site, and installed.

- **Partial specialization:** a machine may be generic, belonging to neither subtype. The task does not specify that every machine must belong to one of these two subtypes.
- **Disjoint specialization:** a machine may belong to at most one subtype; it cannot be both a CNC mill and an injection molder.
- Example extra attributes: CNC axis_count and spindle_rpm; injection-molder clamp_force_kn (kilonewtons) and screw_diameter_mm (millimetres).
- Example measurements must be positive; axis counts and spindle speeds must be integers. These extra attributes and rules are illustrative modeling choices, not observations about the legacy dataset.

## Alternative A — one table with a discriminator

[Complete schema: inheritance-single-table.sql](inheritance-single-table.sql)

All common and subtype attributes live in machine. The discriminator machine_type accepts generic, cnc_mill, or injection_molder. A named CHECK constraint requires the selected subtype's attributes and rejects attributes belonging to the other subtype. Generic machines have no subtype attributes.

This representation needs no joins to read a complete machine. Its tradeoff is nullable subtype columns and a larger CHECK expression as more subtypes are added. SQLite CHECK constraints can accept a NULL result, so the subtype branches explicitly require their mandatory values to be non-NULL.

## Alternative B — a parent table and separate subtype tables

[Complete schema: inheritance-separate-tables.sql](inheritance-separate-tables.sql)

machine stores common attributes. cnc_mill and injection_molder store their own attributes and share the parent's machine_id as both primary key and foreign key. A parent with no child is a generic machine.

Foreign keys prevent orphan children when PRAGMA foreign_keys=ON is enabled on each connection. They do not prevent a machine appearing in both child tables, so four triggers check INSERT and machine_id UPDATE in both directions. Deleting a parent cascades to its child; changing a referenced parent ID is rejected.

This representation separates subtype attributes cleanly and makes subtype-specific required columns natural. Its tradeoff is joins and cross-table triggers to enforce disjointness. To switch subtype, remove the old child before inserting the new child, in one transaction.

## Decision — one sentence

I would ship the single-table alternative for these two small subtypes because one discriminator and explicit CHECK constraints enforce disjointness without additional joins or cross-table triggers.

## Executable proof

- [Proof script](prove_inheritance.py)
- [Actual execution results, including each rejected SQL statement](inheritance-results.txt)

From the portfolio root, run:

```bash
uv run python Module02/prove_inheritance.py
```

uv run selects the project's environment; python executes the proof script. It creates two independent in-memory databases, loads each alternative, and prints PASS messages for verified assertions. Running it does not create or change a persistent database.

The checks accept a generic machine, a CNC mill, and an injection molder in both alternatives; reject unknown or missing discriminators, conflicting/missing attributes, invalid measurements, duplicate identifiers, orphan children, and cross-subtype membership; and verify delete behavior. Both alternatives reconstruct the same machine identities and subtype memberships. The fixtures are synthetic demonstration data.

These are alternative machine/subtype schemas for this exercise, not migrations of legacy.db or replacements for the Task 3 maintenance contract. Run each SQL schema only against its own new empty database. SQLite DATE declarations alone are not full date validation; keep application validation from Task 3.

# Reflection 6b — choose the data shape and accept the cost

## Take-away

The main point I want to remember is that a data shape does not force a separate database product. SQLite can store relational rows, JSON metadata, and keyed session values. A second engine needs a measured reason, like the large reporting workload in Module 6a, rather than a different label for the data.

## What was useful?

The JSON plans make a small syntax choice visible. Both queries found the same 334 Fanuc devices, but json_extract used the expression index while the shorthand query scanned. Matching the result is necessary, but it does not mean the database did the same work. The constraint tests also show that valid JSON is not the same as a valid device document: scalar 42 is valid JSON even though it has no vendor or firmware fields.

The two-writer fallback connects transactions to a concrete counter. The second writer could not proceed while the first held an IMMEDIATE transaction. After the first committed, retrying an atomic increment kept both updates. Reading a value first and later writing a previously calculated replacement lost one increment. Correct transaction handling and correct application logic are both needed.

## What needs care?

The session benchmark depends on more than the store's name. On this Python installation, shelve uses dbm.sqlite3 underneath. Serialization, transaction boundaries, caching, and the access API differ from the direct SQLite table, so the times are not proof that one underlying engine is universally better. The repeated measurements and backend record make that limitation visible.

ACID describes transaction guarantees; it does not automatically make business decisions correct. BASE describes a distributed design that accepts temporary inconsistency to support availability. CAP concerns the conflict between linearizable consistency and availability during a network partition, not a rule that every local database must pick two properties. The local tests did not create a distributed partition or measure a remote service. [Theory notes and references](../Module06b/README.md#acid-base-and-cap-in-these-experiments).

## Exploration and project connection

The coursework supports keeping the proposed production-line application's operational records together in SQLite, using constraints and transactions, and measuring reporting before adding another copy. The project ticket starts with the supervisor's decision and a first query. Its records will be synthetic because no AKL production data is available; the generator and project application are still proposed work.

## Interaction, help, and remaining discussion

No live pod defence, instructor feedback, or shared PostgreSQL outage is claimed. The assignment's local fallback was executed, and the decision has written self-review answers for the later pod exchange. The actual question, feedback, and any resulting change should be recorded after that discussion. The course instructions, Python backend information, official SQLite documentation, and saved results are the references used here. No peer contribution or teaching-repository change is attributed without evidence.

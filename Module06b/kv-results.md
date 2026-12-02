# Key-value homework — measured results

Fresh files; prebuilt rows; one full discarded warm-up per store, then three runs alternating order. Shelve set includes sync; SQLite set includes one batch commit. Get loops fetch every value after writes. Setup, close/reopen and validation excluded from timing. No crash or concurrency test. API, serialization, transaction and durability defaults differ; this is an application-path comparison.

Shelf backend: dbm.sqlite3 (dbm.sqlite3).

| Store | Set 20,000 median ms | Get 20,000 median ms | Set range ms | Get range ms |
| --- | ---: | ---: | --- | --- |
| shelve | 36150.3 | 231.9 | 33746.9–38968.8 | 206.7–270.8 |
| sqlite | 115.0 | 1951.9 | 50.5–130.3 | 1727.6–1989.3 |

All values, counts, missing keys, and full contents after normal close/reopen verified on every run.

[All samples and settings](kv-results.json) · [Script](kv_compare.py)

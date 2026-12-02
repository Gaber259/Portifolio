"""Homework: 20,000 persisted session values through shelve and SQLite."""
import dbm
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import shelve
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent
N, RUNS = 20_000, 3
ROWS = [(f'session-{i}', f'user-{i%100}:filter=city:{i%4}') for i in range(N)]


def run_shelf(path):
    with shelve.open(str(path), flag='n') as store:
        backend = type(store.dict).__module__
        start = perf_counter()
        for key,value in ROWS:
            store[key] = value
        store.sync()
        set_ms = (perf_counter()-start)*1000
        start = perf_counter()
        found = [store[key] for key,_ in ROWS]
        get_ms = (perf_counter()-start)*1000
        if found != [v for _,v in ROWS] or len(store) != N or 'missing' in store:
            raise ValueError('Shelf read/count/missing-key check failed')
    with shelve.open(str(path), flag='r') as store:
        if any(store[key] != value for key,value in ROWS) or len(store) != N:
            raise ValueError('Shelf reopen check failed')
    return {'set_ms':set_ms,'get_ms':get_ms,'backend':backend,'dbm_type':dbm.whichdb(str(path))}


def run_sqlite(path):
    con = sqlite3.connect(path)
    try:
        con.execute('CREATE TABLE session(k TEXT PRIMARY KEY NOT NULL, v TEXT NOT NULL) STRICT')
        settings = {key:con.execute('PRAGMA '+key).fetchone()[0] for key in ('journal_mode','synchronous')}
        start = perf_counter()
        con.executemany('INSERT INTO session(k,v) VALUES(?,?)', ROWS)
        con.commit()
        set_ms = (perf_counter()-start)*1000
        start = perf_counter()
        found = [con.execute('SELECT v FROM session WHERE k=?',[key]).fetchone()[0] for key,_ in ROWS]
        get_ms = (perf_counter()-start)*1000
        if found != [v for _,v in ROWS] or con.execute('SELECT COUNT(*) FROM session').fetchone()[0] != N:
            raise ValueError('SQLite read/count check failed')
        if con.execute('SELECT v FROM session WHERE k=?',['missing']).fetchone() is not None:
            raise ValueError('SQLite missing-key check failed')
    finally:
        con.close()
    con = sqlite3.connect(path)
    try:
        if con.execute('SELECT k,v FROM session ORDER BY k').fetchall() != sorted(ROWS):
            raise ValueError('SQLite reopen check failed')
    finally:
        con.close()
    return {'set_ms':set_ms,'get_ms':get_ms,'settings':settings}


def main():
    samples = {'shelve':[],'sqlite':[]}
    with TemporaryDirectory(prefix='module06b-kv-') as tmp:
        for repetition in range(-1,RUNS):
            order = ('shelve','sqlite') if repetition % 2 == 0 else ('sqlite','shelve')
            for name in order:
                path = Path(tmp)/f'{name}-{repetition}'
                result = (run_shelf if name == 'shelve' else run_sqlite)(path)
                if repetition >= 0:
                    samples[name].append(result)
                print(f'{name} run {repetition}: set={result["set_ms"]:.1f} ms get={result["get_ms"]:.1f} ms',flush=True)
    stats = {name:{metric:{'median':median(v[metric] for v in values),
                           'min':min(v[metric] for v in values),'max':max(v[metric] for v in values)}
                  for metric in ('set_ms','get_ms')} for name,values in samples.items()}
    result = {'run_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
              'sqlite':sqlite3.sqlite_version,'platform':platform.platform(),'rows':N,'runs':RUNS,
              'samples':samples,'stats':stats,
              'checks':'All values, counts, missing keys, and full contents after normal close/reopen verified on every run.',
              'method':'Fresh files; prebuilt rows; one full discarded warm-up per store, then three runs alternating order. '
                       'Shelve set includes sync; SQLite set includes one batch commit. Get loops fetch every value after writes. '
                       'Setup, close/reopen and validation excluded from timing. No crash or concurrency test. '
                       'API, serialization, transaction and durability defaults differ; this is an application-path comparison.'}
    (HERE/'kv-results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    lines = ['# Key-value homework — measured results','',result['method'],'',
             f"Shelf backend: {samples['shelve'][0]['backend']} ({samples['shelve'][0]['dbm_type']}).",'',
             '| Store | Set 20,000 median ms | Get 20,000 median ms | Set range ms | Get range ms |',
             '| --- | ---: | ---: | --- | --- |']
    for name in samples:
        a,b = stats[name]['set_ms'],stats[name]['get_ms']
        lines.append(f"| {name} | {a['median']:.1f} | {b['median']:.1f} | {a['min']:.1f}–{a['max']:.1f} | {b['min']:.1f}–{b['max']:.1f} |")
    lines += ['',result['checks'],'','[All samples and settings](kv-results.json) · [Script](kv_compare.py)']
    (HERE/'kv-results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines),flush=True)


if __name__ == '__main__':
    main()

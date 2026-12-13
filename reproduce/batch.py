"""Measure scalar and native batch performance."""
import csv
import json
import subprocess
from pathlib import Path
from verify import pin_cpu

from arccompiler import compiler
build = Path('_build')
build.mkdir(exist_ok=True)
data = Path('data')
flags = {'scalar':['-O2','-fno-tree-vectorize'], 'vector':['-O3','-march=native']}
results = {}
core = pin_cpu()
with compiler() as (gcc, env):
    for mode, options in flags.items():
        subprocess.run([gcc,*options,'inputs/ARC_dastur.c','-o',str(build/(mode+'.exe'))],env=env,check=True)
for mode, options in flags.items():
    executable = (build / (mode + '.exe')).resolve()
    print('Batch benchmark', mode, flush=True)
    raw = subprocess.check_output([str(executable),'3000'])
    (data / (mode+'.tsv')).write_bytes(raw)
    records = list(csv.DictReader(raw.decode('utf8').splitlines(),delimiter='\t'))
    if len(records)!=31:
        raise ValueError(f'Expected 31 components, got {len(records)}')
    for entry in records:
        name = entry['name']
        identity = [entry['checksum'], int(entry['block_bytes'])]
        row = results.setdefault(name,{'identity':identity})
        if row['identity']!=identity or float(entry['ns_per_byte'])<=0:
            raise ValueError('Batch check failed for '+name)
        row[mode]=float(entry['ns_per_byte'])
        row[mode+'_ticks']=float(entry['cycles_per_byte'])
if len(results)!=31:
    raise ValueError('Batch labels are inconsistent')
with (data/'batch.json').open('w',encoding='utf8') as file:
    json.dump(dict(affinity=core,flags=flags,states=1024,repetitions=3000,best_of=7,values=results),file,indent=2)

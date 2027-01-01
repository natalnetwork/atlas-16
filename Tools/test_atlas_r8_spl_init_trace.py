from pathlib import Path
import sys
from atlas_r8_spl_init_trace import PATCH
from atlas_r8_spl_handoff_trace import analyze
old,new,log=map(Path,sys.argv[1:4]);n=0
for p,rows in PATCH.items():
    a=(old/p).read_text();b=(new/p).read_text()
    for x,y in reversed(rows):assert b.count(y)==1;b=b.replace(y,x,1);n+=1
    assert a==b;n+=1
r=analyze(log.read_text());assert r['valid_marker_order'] and r['last_handoff_marker']==[21]*20 and r['reported_sdram_bytes']==[1073741824]*20 and not r['physical_access_allowed'];n+=1
print(f'PASS {n} R4 marker-only source and physical R3 localization checks')

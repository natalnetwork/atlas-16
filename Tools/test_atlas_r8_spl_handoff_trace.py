from pathlib import Path
from atlas_r8_spl_handoff_trace import PATCHES,HANDOFF_LABELS,analyze
import sys
old,new=map(Path,sys.argv[1:3]);n=0
for p,rows in PATCHES.items():
    a=(old/p).read_text();b=(new/p).read_text()
    for x,y in reversed(rows):assert b.count(y)==1;b=b.replace(y,x,1);n+=1
    assert a==b;n+=1
P='U-Boot SPL 2017.03\n';lines=['Atlas16 SPL HANDOFF %02d %s\n'%(i,v) for i,v in HANDOFF_LABELS.items()]
for i in range(13):
    r=analyze(P+''.join(lines[:i]));assert r['valid_marker_order'] and r['last_handoff_marker']==([12+i] if i else [None]) and not r['physical_access_allowed'];n+=1
for bad in [lines[0],P+lines[1],P+lines[0]*2,P+lines[0].replace('RELOCATE','WRONG')]:assert not analyze(bad)['valid_marker_order'];n+=1
assert analyze(P+'Atlas16 SPL SDRAM size bytes=1073741824\n'+lines[0])['reported_sdram_bytes']==[1073741824];n+=1
print(f'PASS {n} R3 source and trace localization checks; actual R3 hardware still open')

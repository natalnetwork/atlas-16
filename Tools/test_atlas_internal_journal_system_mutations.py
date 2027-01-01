#!/usr/bin/env python3
"""Reject three compiling weakening mutations in actual isolated ARM Linux."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'Software/tools/atlas_internal_journal_scope.c').read_text()
cases={
 'ignore-complete-mount-table':('&&table_ok(s)&&','&&((void)table_ok,1)&&'),
 'forget-sticky-loss':('if(s->lost)return AVI_INTENT_LOST;','if(s->lost)s->lost=0;'),
 'ignore-private-group':('&&s->st_gid==0',''),
}
with tempfile.TemporaryDirectory() as td:
    for name,(old,new) in cases.items():
        assert src.count(old)==1,name
        f=Path(td)/(name+'.c');f.write_text(src.replace(old,new,1))
        r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_internal_journal_system.py'),*sys.argv[1:],'--scope-source',str(f)],capture_output=True,text=True,timeout=180)
        assert r.returncode and 'ATLAS INTERNAL VM FAIL' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
        print('REJECT',name,flush=True)
print('PASS three actual ARM-system scope mutations')

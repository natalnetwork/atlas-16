#!/usr/bin/env python3
"""Prove scope tests reject plausible weakening of the new private ext4 profile."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'Software/tools/atlas_vfat_release.c').read_text()
cases={
 'wrong-filesystem':('NULL,0,0,0,"ext4",1);','NULL,0,0,0,"vfat",1);'),
 'allow-propagation':('NULL,0,0,0,"ext4",1);','NULL,0,0,0,"ext4",0);'),
 'wrong-root':('"/run/atlas16/internal",id,major,minor','"/run/atlas16/exchange",id,major,minor'),
 'ignore-alias':('if(same_device)alias=1;','if(same_device)alias=0;'),
 'ignore-nested':('conflict=1;','conflict=0;'),
 'ignore-device':('if(!same_device||strcmp(decoded_point,path)','if(strcmp(decoded_point,path)'),
}
with tempfile.TemporaryDirectory() as td:
    for name,(old,new) in cases.items():
        assert src.count(old)==1,name
        f=Path(td)/(name+'.c');f.write_text(src.replace(old,new,1))
        r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_internal_ext4_mountinfo.py'),'--source',str(f)],capture_output=True,text=True,timeout=60)
        assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stderr)
        print('REJECT',name)
print('PASS six internal mount scope mutations')

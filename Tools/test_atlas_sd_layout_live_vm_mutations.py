#!/usr/bin/env python3
"""Actual generic ARM VM fault injection; expected test refusal, never media."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Software/tools/atlas_sd_layout_live.c'
def main():
    original=src.read_text()
    mutants=[
        ('skip raw descriptor identity and sequence',
         [('major(s.st_rdev)!=disk.major||\n       minor(s.st_rdev)!=disk.minor||',''),
          ('actual_seq!=seq||',''),
          ('&&actual_seq==seq','')]),
        ('skip canonical raw MBR check',
         [('atlas_sd_layout_check(a,sizeof a,&x,&out)',
           '((out.internal=x.parts[2].device),(out.exchange=x.parts[3].device),(out.diskseq=x.diskseq),1)')])]
    for label,changes in mutants:
        changed=original
        for old,new in changes:
            assert changed.count(old)==1,(label,old)
            changed=changed.replace(old,new)
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/src.name;f.write_text(changed)
            r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_sd_layout_live_vm.py'),*sys.argv[1:],'--live-source',str(f)],capture_output=True,text=True,timeout=180)
            assert r.returncode!=0 and 'ATLAS SD LAYOUT VM FAIL' in r.stderr and '!atlas_sd_layout_capture(fd,disk,seq,&r)' in r.stderr and 'CalledProcessError' not in r.stderr,(label,r.stdout,r.stderr)
            print('PASS actual VM rejected compiling mutation:',label)
if __name__=='__main__':main()

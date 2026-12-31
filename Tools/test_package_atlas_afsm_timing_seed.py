#!/usr/bin/env python3
"""Verify placement-only R5 packaging against actual supplied R4 reports.
Synthetic altered manifests below exercise rejection, not timing results.
"""
import argparse,io,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_afsm_timing_fix_r5 import package,NAME
from review_atlas_afsm_timing_fix import review,get_rows

def write_rows(path,rows):
    with tarfile.open(path,'w:gz') as f:
        for name,data in rows.items():
            i=tarfile.TarInfo(name);i.size=len(data);f.addfile(i,io.BytesIO(data))
def main():
    p=argparse.ArgumentParser();p.add_argument('r4',type=Path);p.add_argument('evidence',type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'r5.zip';package(a.r4,a.evidence,out)
        with zipfile.ZipFile(a.r4) as z,zipfile.ZipFile(out) as n:
            old={x.split('/',1)[1]:z.read(x) for x in z.namelist()}
            new={x.split('/',1)[1]:n.read(x) for x in n.namelist()}
            assert old.keys()==new.keys()
            assert {k for k in old if old[k]!=new[k]}=={'SOURCE-SHA256SUMS','atlas_afsm_map.qsf','refit.sh','START-HIER.txt'}
            assert new['atlas_afsm_map.qsf']==old['atlas_afsm_map.qsf']+b'set_global_assignment -name SEED 2\n'
            assert b'ERGEBNISDATEI: %s' in new['refit.sh'] and b'Atlas16-AFSM-TimingFix-R5-Evidence.tar.gz' in new['refit.sh']
            n.extractall(d)
        root=d/NAME
        subprocess.run(['bash','-n','refit.sh','synth.sh'],cwd=root,check=True)
        subprocess.run(['sha256sum','--strict','-c','SOURCE-SHA256SUMS'],cwd=root,check=True,stdout=subprocess.DEVNULL)
        try:review(a.evidence,out)
        except ValueError as e:assert 'changed SOURCE-SHA256SUMS' in str(e)
        else:raise AssertionError('R4 evidence accepted for R5')
        rows=get_rows(a.evidence);rows['SOURCE-SHA256SUMS']=new['SOURCE-SHA256SUMS']
        fake=d/'wrong-seed.tar.gz';write_rows(fake,rows)
        try:review(fake,out)
        except ValueError as e:assert 'wrong R5 actual fitting seed' in str(e),e
        else:raise AssertionError('copied manifest with actual seed 1 accepted')
        print('PASS R5 exact placement-only delta; source/Qsys pin, script and checksums; wrong R4 manifest and copied manifest with seed 1 both rejected')
if __name__=='__main__':main()

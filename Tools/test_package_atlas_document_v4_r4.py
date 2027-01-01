#!/usr/bin/env python3
"""Placement-only R4 from actual better R2; rejected R3 remains separate."""
import argparse, io, json, subprocess, tempfile, zipfile
from pathlib import Path
try: from package_atlas_document_v4_r4 import package, NAME, MAP_NAME, require_seed
except ImportError as e: raise AssertionError('missing R4 placement-only kit') from e
from review_atlas_document_v4_map import kit_data

def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {n.split('/',1)[1]:z.read(n) for n in z.namelist()}

def reject(call):
    try:call()
    except ValueError:return
    raise AssertionError('wrong source/seed accepted')

def main():
    p=argparse.ArgumentParser();
    for n in ('r2','r2e','r3','r3e'):p.add_argument(n,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'r4.zip';package(a.r2,a.r2e,a.r3,a.r3e,out)
        with zipfile.ZipFile(a.r2) as z:old=unpack(z.read('Atlas16-Document-v4-Rebuild-Fit-R2/source-map-r2.zip'))
        with zipfile.ZipFile(out) as z:
            new=unpack(z.read(NAME+'/source-map-r4.zip'));assert z.testzip() is None;z.extractall(d)
        assert old.keys()==new.keys()
        assert {k for k in old if old[k]!=new[k]}=={'SOURCE-SHA256SUMS','atlas_document_v4_map.qsf','synth.sh','START-HIER.txt','map-review.json'}
        assert new['atlas_document_v4_map.qsf']==old['atlas_document_v4_map.qsf']+b'set_global_assignment -name SEED 2\n'
        assert json.loads(new['map-review.json'])['kit_name']==MAP_NAME
        assert json.loads(new['map-review.json'])['placement_seed']==2
        root=d/NAME
        kit_data(root/'source-map-r4.zip');subprocess.run(['python', 'rebuild.py','extract','source-map-r4.zip',str(root)],cwd=root,check=True)
        subprocess.run(['bash','-n','run.sh','fit.sh'],cwd=root,check=True)
        subprocess.run(['bash','-n','synth.sh'],cwd=root/MAP_NAME,check=True)
        subprocess.run(['sha256sum','--strict','-c','SOURCE-SHA256SUMS'],cwd=root/MAP_NAME,check=True,stdout=subprocess.DEVNULL)
        assert require_seed(b'; Fitter Initial Placement Seed ; 2 ;\n',2)==2
        reject(lambda:require_seed(b'; Fitter Initial Placement Seed ; 1 ;\n',2))
        reject(lambda:require_seed(b'; Fitter Initial Placement Seed ; 2 ;\n; Fitter Initial Placement Seed ; 2 ;\n',2))
        reject(lambda:package(a.r3,a.r3e,a.r2,a.r2e,d/'bad.zip'))
        reject(lambda:package(a.r2,a.r3e,a.r3,a.r2e,d/'bad2.zip'))
        reject(lambda:package(a.r2,a.r2e,a.r3,a.r3e,out))
    print('PASS R4 placement-only actual R2/R3 gate, exact source whitelist, seed report and wrong-evidence refusals')
if __name__=='__main__':main()

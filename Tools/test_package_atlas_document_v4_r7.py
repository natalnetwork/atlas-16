#!/usr/bin/env python3
"""Placement-only R7 from actual best R6; exact source and actual seed gate."""
import argparse, io, json, subprocess, tempfile, zipfile
from pathlib import Path
try: from package_atlas_document_v4_r7 import package, NAME, MAP_NAME
except ImportError as e: raise AssertionError('missing R7 placement-only kit') from e
from review_atlas_document_v4_map import kit_data
from review_atlas_document_v4_rebuild_fit import require_seed

def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {n.split('/',1)[1]:z.read(n) for n in z.namelist()}

def reject(call):
    try:call()
    except ValueError:return
    raise AssertionError('invalid source/evidence accepted')

def main():
    p=argparse.ArgumentParser();p.add_argument('r6',type=Path);p.add_argument('evidence',type=Path);p.add_argument('r2e',type=Path);p.add_argument('detail',type=Path);p.add_argument('detailkit',type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'r7.zip';package(a.r6,a.evidence,a.detail,a.detailkit,out)
        with zipfile.ZipFile(a.r6) as z:old=unpack(z.read('Atlas16-Document-v4-Rebuild-Fit-R6/source-map-r6.zip'))
        with zipfile.ZipFile(out) as z:
            new=unpack(z.read(NAME+'/source-map-r7.zip'));assert z.testzip() is None;z.extractall(d)
        assert old.keys()==new.keys()
        assert {k for k in old if old[k]!=new[k]}=={'SOURCE-SHA256SUMS','atlas_document_v4_map.qsf','synth.sh','START-HIER.txt','map-review.json'}
        assert new['atlas_document_v4_map.qsf']==old['atlas_document_v4_map.qsf'].replace(b'set_global_assignment -name SEED 2\n',b'set_global_assignment -name SEED 3\n')
        assert json.loads(new['map-review.json'])['kit_name']==MAP_NAME and json.loads(new['map-review.json'])['placement_seed']==3 and json.loads(new['map-review.json'])['key_reset_qualified'] is True
        assert b'NUM_PARALLEL_PROCESSORS 4' in new['atlas_document_v4_map.qsf']
        root=d/NAME;kit_data(root/'source-map-r7.zip');subprocess.run(['python','rebuild.py','extract','source-map-r7.zip',str(root)],cwd=root,check=True)
        subprocess.run(['bash','-n','run.sh','fit.sh'],cwd=root,check=True);subprocess.run(['bash','-n','synth.sh'],cwd=root/MAP_NAME,check=True)
        subprocess.run(['sha256sum','--strict','-c','SOURCE-SHA256SUMS'],cwd=root/MAP_NAME,check=True,stdout=subprocess.DEVNULL)
        assert require_seed(b'; Fitter Initial Placement Seed ; 3 ;\n',3)==3
        reject(lambda:require_seed(b'; Fitter Initial Placement Seed ; 2 ;\n',3))
        reject(lambda:package(a.r6,a.r2e,a.detail,a.detailkit,d/'bad.zip'));reject(lambda:package(a.r6,a.evidence,a.detail,a.detailkit,out))
    print('PASS R7 exact R6 source whitelist, seed-only delta, actual R6/seed validation and wrong evidence refusal')
if __name__=='__main__':main()

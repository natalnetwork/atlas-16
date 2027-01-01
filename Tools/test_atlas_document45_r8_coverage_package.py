#!/usr/bin/env python3
"""Actual exact R8 source-bound coverage package test."""
import json,sys,tempfile,zipfile
from pathlib import Path
from package_atlas_document45_r7_coverage import package
from review_atlas_document45_hid_fit import sha

def main(fit,kit):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'r8.zip'
        package(fit,kit,p,variant='r8')
        with zipfile.ZipFile(p) as z:
            gate=json.loads(z.read('Atlas16-Document45-HID-Fit-R8-Seed3-Coverage/gate.json'))
            assert gate['source_kit_sha256']==sha(kit.read_bytes())
            assert gate['fit_evidence_sha256']==sha(fit.read_bytes())
            assert gate['status']=='exact_r8_coverage_diagnostic_only'
            assert gate['physical_access_allowed'] is False
            run=z.read('Atlas16-Document45-HID-Fit-R8-Seed3-Coverage/cdc.sh')
            assert b'Atlas16-Document45-HID-Fit-R8-Seed3-Coverage-Evidence.tar.gz' in run
        try:package(fit,kit,Path(td)/'wrong.zip')
        except ValueError:pass
        else:raise AssertionError('R8 accepted as R7')
    print('PASS R8 source binding and separate exact R7/R8 identities')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

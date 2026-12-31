#!/usr/bin/env python3
"""Check actual literal QSF targeting, not Tcl evaluation of QSF text."""
import argparse,shlex,zipfile
from package_atlas_afsm_timing_fix_r7 import NODES

def verify(path):
    with zipfile.ZipFile(path) as z:
        qsf=z.read(next(n for n in z.namelist() if n.endswith('/atlas_afsm_map.qsf'))).decode()
    got={}
    for line in qsf.splitlines():
        if line.startswith('set_instance_assignment -name SYNCHRONIZER_IDENTIFICATION ') or line.startswith('set_instance_assignment -name SYNCHRONIZATION_REGISTER_CHAIN_LENGTH '):
            args=shlex.split(line)
            assert len(args)==6 and args[4]=='-to',args
            # Quartus QSF parser retained braces literally in actual R7
            # errors 136021; existing fitted QSF targets raw bus names.
            assert not args[5].startswith('{') and not args[5].endswith('}'),args[5]
            assert (args[2],args[5]) not in got,args
            got[args[2],args[5]]=args[3]
    expected={('SYNCHRONIZER_IDENTIFICATION',n):'FORCED IF ASYNCHRONOUS' for n,_ in NODES}
    expected.update({('SYNCHRONIZATION_REGISTER_CHAIN_LENGTH',n):str(l) for n,l in NODES})
    assert got==expected,(got,expected)
    print('PASS 14 exact literal QSF assignments, seven fitted synchronizer targets')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kit');verify(p.parse_args().kit)

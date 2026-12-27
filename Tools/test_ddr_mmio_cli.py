#!/usr/bin/env python3
"""The native CLI refuses any hardware mode on a non-HPS system."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Software/tools'
with tempfile.TemporaryDirectory() as d:
    for mode in ('probe','run','r2'):
        target=Path(d)/mode
        flags=['-DATLAS_ENABLE_DIAG_WRITE'] if mode!='probe' else []
        if mode=='r2':flags+=['-DATLAS_RUN_OPTION="--run-confirmed-r2"']
        subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',*flags,str(src/'atlas_ddr_mmio_probe.c'),str(src/'atlas_ddr_diag_host.c'),'-o',str(target)],check=True)
        args=['--inspect-diagnostic-mailbox'] if mode=='probe' else [('--run-confirmed-r2' if mode=='r2' else '--run-confirmed-r1'),'12345678-1234-1234-1234-123456789abc','a'*64,'--erase-verified-atlas-window']
        p=subprocess.run([str(target),*args],capture_output=True,text=True)
        assert p.returncode==3 and 'no MMIO opened' in p.stderr,(mode,p)
        h=subprocess.run([str(target),'--anything-else'],capture_output=True,text=True);assert h.returncode==2
        if mode=='r2':
            args[0]='--run-confirmed-r1'
            assert subprocess.run([str(target),*args],capture_output=True).returncode==2
        if mode=='probe':
            p=subprocess.run([str(target),'--run-confirmed-r1','x','y','--erase-verified-atlas-window'],capture_output=True,text=True);assert p.returncode==2
print('PASS read-only and optional controlled-scan CLI deny non-ARM targets and wrong invocation')

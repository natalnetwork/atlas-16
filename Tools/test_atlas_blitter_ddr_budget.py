#!/usr/bin/env python3
"""Measure actual blitter/shared-bus cycles against bounded synthetic DDR."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--contend',choices=(0,1,2,3),type=int);a=p.parse_args()
    iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    top='tb_atlas_blitter_ddr_budget'
    files=(top+'.sv','blitter.sv','atlas_mem_burst_arbiter.sv','atlas_ddr_client_bridge.sv',
           'atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv','tb_ddr_peer_sparse_model.sv')
    with tempfile.TemporaryDirectory() as td:
        for c in ((0,1,2,3) if a.contend is None else (a.contend,)):
            exe=Path(td)/'sim'
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,f'-P{top}.CONTEND={c}','-o',str(exe),*[str(hw/f) for f in files]],check=True)
            subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],check=True,timeout=900)
if __name__=='__main__':main()

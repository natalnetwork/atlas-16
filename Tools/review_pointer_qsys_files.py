#!/usr/bin/env python3
"""Check actual generated ABI 1.1 Qsys plus custom source identity, no MMIO."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from verify_hps_ddr_generated import review
from verify_extended_hps import require
def review_files(root):
    root=root.resolve(strict=True)
    gen=root/'atlas_ddr_hps'/'synthesis'
    require(not any(p.is_symlink() for p in gen.rglob('*')),'generated symlink rejected')
    res=review(root/'atlas_ddr_hps.sopcinfo',gen/'atlas_ddr_hps.v',native_pointer=True)
    sources={}
    for kind,names in {
        'atlas_hps_avalon_agent':('atlas_hps_avalon_agent.sv','atlas_hps_avalon_agent_pointer.sv'),
        'atlas_hps_ddr_guard':('atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv')
    }.items():
        for name in names:
            expected=root/'ip'/kind/name
            actual=gen/'submodules'/name
            require(expected.is_file() and actual.is_file() and not expected.is_symlink() and expected.read_bytes()==actual.read_bytes(),'missing/stale generated '+name)
            sources[name]=hashlib.sha256(actual.read_bytes()).hexdigest()
    qip=gen/'atlas_ddr_hps.qip'
    refs=re.findall(r'\[file join \$::quartus\(qip_path\) "([^"]+)"\]',qip.read_text())
    require(refs and all((qip.parent/x).resolve().is_relative_to(root) and (qip.parent/x).exists() for x in refs),'broken/untrusted generated QIP refs')
    require(any(Path(x).name=='atlas_hps_avalon_agent_pointer.sv' for x in refs),'pointer source not in generated QIP')
    res.update(custom_source_sha256=sources)
    return res
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('qsys_root',type=Path);a=p.parse_args()
    try:print(json.dumps(review_files(a.qsys_root),indent=2))
    except (ValueError,OSError,TypeError) as e:sys.exit(f'FAIL: {e}')

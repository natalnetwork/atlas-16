"""Exact pinned-source patch test; no hardware calls, no build."""
import argparse,contextlib,io,json,shutil,tempfile
from pathlib import Path
from prepare_atlas_protected_kernel import COMMIT,ARCHIVE_SHA,sha
from patch_atlas_target_bridge_readback import PINS,patch

def fixture(src,d):
    for name in PINS:
        p=d/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/name,p)
    (d/'include/linux/fpga').mkdir(parents=True)
    (d/'atlas16-source-manifest.json').write_text(json.dumps({'commit':COMMIT,'archive_sha256':ARCHIVE_SHA,'physical_access_allowed':False}))
def reject(fn):
    try:fn()
    except (ValueError,OSError):return
    raise AssertionError('unsafe source accepted')
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('pinned_unmodified_source',type=Path);s=a.parse_args().pinned_unmodified_source
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)/'good';fixture(s,d)
        with contextlib.redirect_stdout(io.StringIO()):r=patch(d)
        assert r['physical_access_allowed'] is False
        for n,digest in r['patched_files'].items():assert sha(d/n)==digest
        assert 'atlas_target_f2s_bridge_readback' in (d/'drivers/fpga/altera-fpga2sdram.c').read_text()
        assert 'atlas_target_hps_bridge_readback' in (d/'drivers/fpga/altera-hps2fpga.c').read_text()
        b=(d/'drivers/fpga/fpga-bridge.c').read_text()
        assert b.index('bridge->info = info')>b.index('if (!mutex_trylock')
        reject(lambda:patch(d))
        for i,name in enumerate(PINS):
            d=Path(td)/str(i);fixture(s,d);f=d/name;f.write_bytes(f.read_bytes()+b'\n')
            before={n:sha(d/n) for n in PINS}
            reject(lambda:patch(d))
            assert before=={n:sha(d/n) for n in PINS} and not (d/'include/linux/fpga/atlas16-bridge-witness.h').exists()
    print('PASS 8 pinned-source patch groups; exact source drift refused before modification')
if __name__=='__main__':main()

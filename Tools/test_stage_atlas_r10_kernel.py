#!/usr/bin/env python3
"""Check exact R9 source transforms for a read-only R10 kernel candidate."""
import argparse
from pathlib import Path
from stage_atlas_r10_kernel import plan,BASE_PINS
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args()
    outputs,rec=plan(a.source.resolve())
    assert rec['physical_access_allowed'] is False and rec['lw_effect_caller_present'] is False
    reset=outputs['drivers/reset/reset-socfpga.c'].decode()
    assert 'atlas_r10_reset_readback' in reset and 'atlas_r10_reset_matches != 1' in reset
    helper=reset[reset.index('int atlas_r10_reset_readback'):reset.index('static int a10_reset_init')]
    assert helper.count('readl(')==5 and 'writel(' not in helper and 'ioremap(' not in helper
    obs=outputs['drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.c'].decode()
    assert obs.count('r10_reset_check(')==3
    assert 'atlas_lw_diag_kernel_once(' not in obs
    assert '0x1040001f' in obs and '0x20010140' in obs
    assert len(outputs)==14
    from stage_atlas_r10_kernel import patch_reset,patch_observer
    for func,name in ((patch_reset,'drivers/reset/reset-socfpga.c'),(patch_observer,'drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.c')):
        orig=(a.source/name).read_bytes()
        try:func(orig+b'\n/* mutation */\n')
        except ValueError:pass
        else:raise AssertionError('source drift accepted')
    print('PASS R10 exact read-only kernel transform; two source mutation refusals')
if __name__=='__main__':main()

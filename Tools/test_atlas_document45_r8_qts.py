#!/usr/bin/env python3
"""Compare actual converted R8 QTS against pinned isolation-only reference."""
import sys
from pathlib import Path
from atlas_document45_r8_qts import review_qts,normalize
def main(old,new):
    a={p.name:p.read_bytes() for p in old.glob('*.h')}
    b={p.name:p.read_bytes() for p in new.glob('*.h')}
    r=review_qts(a,b)
    assert r['ddr_controller_defines']==70 and r['pll_defines']==68
    assert r['pinmux_changed_words']==5 and r['iocsr_changed_words']==49
    assert r['boot_qualified'] is False
    assert normalize(b['sdram_config.h']).count(b'#define CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST')==1
    def reject(name,raw):
        try:review_qts(a,{**b,name:raw})
        except ValueError:return
        raise AssertionError('accepted changed '+name)
    reject('sdram_config.h',b['sdram_config.h'].replace(b'0x1FF',b'0x3FFF',1))
    reject('pll_config.h',b['pll_config.h']+b'\n#define CFG_HPS_EXTRA 1\n')
    reject('pinmux_config.h',b['pinmux_config.h']+b'\n// changed\n')
    print('PASS actual converted QTS and three mutations refused')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

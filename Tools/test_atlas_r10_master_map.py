#!/usr/bin/env python3
"""Check narrow field positions against official Altera RC11 HPS register map.
Supply the original vendor archive privately; never redistribute its contents."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
PIN='afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);a=p.parse_args()
    assert a.archive.is_file() and not a.archive.is_symlink() and hashlib.sha256(a.archive.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(a.archive) as z:
        assert z.namelist()==['HPS_Reg_Map.CV.revX0.RC11.html']
        s=z.read(z.namelist()[0]).decode()
    dec=json.JSONDecoder()
    def fields(ident):
        m=list(re.finditer(r'\{"id": "'+re.escape(ident)+r'"',s));assert len(m)==1,ident
        o,_=dec.raw_decode(s[m[0].start():]);return {f['name']:f for f in o['fields']}
    def check(ident,expected):
        fs=fields(ident)
        for name,b,w,ac in expected:
            f=fs[name];assert (f['bo'],f['bw'],f['access'])==(b,w,ac),(ident,name)
        return fs
    status=check('reg-sdmmc-status-0xFF704048',[('fifo_count',17,13,'RO'),('data_state_mc_busy',10,1,'RO'),('data_busy',9,1,'RO'),('command_fsm_states',4,4,'RO'),('fifo_full',3,1,'RO'),('fifo_empty',2,1,'RO')])
    idsts=check('reg-sdmmc-idsts-0xFF70408C',[('fsm',13,4,'RO'),('eb',10,3,'RO'),('ais',9,1,'RW'),('ces',5,1,'RW'),('du',4,1,'RW'),('fbe',2,1,'RW')])
    assert dict(idsts['fsm']['enums'])['0x0']=='DMA IDLE'
    assert dict(status['command_fsm_states']['enums'])['0x0'].startswith('Idle')
    check('reg-sdmmc-ctrl-0xFF704000',[('use_internal_dmac',25,1,'RW'),('dma_reset',2,1,'RW'),('fifo_reset',1,1,'RW'),('controller_reset',0,1,'RW')])
    check('reg-sdmmc-bmod-0xFF704080',[('de',7,1,'RW'),('swr',0,1,'RW')])
    check('reg-sdmmc-cmd-0xFF70402C',[('start_cmd',31,1,'RW'),('boot_mode',27,1,'RW'),('disable_boot',26,1,'RW'),('expect_boot_ack',25,1,'RW'),('enable_boot',24,1,'RW')])
    per=check('reg-rstmgr-permodrst-0xFFD05014',[(n,i,1,'RW') for n,i in [('emac0',0),('emac1',1),('usb0',2),('usb1',3),('nand',4),('sdmmc',22),('dma',28),('sdr',29),('uart0',16),('osc1timer0',8),('l4wd0',6)]])
    assert sum(1<<per[n]['bo'] for n in ('emac0','emac1','usb0','usb1','nand','sdmmc','dma'))==0x1040001f
    check('reg-rstmgr-per2modrst-0xFFD05018',[(f'dmaif{i}',i,1,'RW') for i in range(8)])
    print('PASS official RC11 register field positions, 42 fields and mask; no target access')
if __name__=='__main__':main()

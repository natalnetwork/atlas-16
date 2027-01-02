#!/usr/bin/env python3
"""Review the actual compiled R9 -> restricted R10 DTB delta."""
import argparse,copy, tempfile
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,string
try:
    from prepare_atlas_r10_lw_dtb import stage,verify_tree,memreserve
except ImportError:
    stage=verify_tree=memreserve=None
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('--fdtget',required=True,type=Path);p.add_argument('--fdtput',required=True,type=Path);a=p.parse_args()
    assert stage is not None,'missing restricted DTB adapter'
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'r10.dtb';report=stage(a.base,out,a.fdtget,a.fdtput)
        assert out.is_file() and not report['physical_access_allowed'] and not report['alternate_master_proven']
        base=fdt_tree(a.base,str(a.fdtget));tree=fdt_tree(out,str(a.fdtget))
        assert memreserve(a.base.read_bytes())==memreserve(out.read_bytes())==[(0,4096)]
        assert tree['/soc/amba']['status']==string('disabled')
        for path in ('/soc/dwmmc0@ff704000','/soc/ethernet@ff702000','/soc/usb@ffb40000','/soc/serial1@ffc03000','/soc/gpio@ff708000','/i2c_gpio','/leds'):
            assert tree[path]['status']==string('disabled')
        assert tree['/soc/serial0@ffc02000']['status']==string('okay')
        assert tree['/atlas16-kio@ff240000']['status']==string('disabled')
        mutations=[]
        for path in ('/soc/amba','/soc/dwmmc0@ff704000','/soc/ethernet@ff702000','/soc/usb@ffb40000','/atlas16-kio@ff240000','/atlas16-ddr-owner','/soc/base_fpga_region'):
            m=copy.deepcopy(tree);m[path]['status']=string('okay');mutations.append(m)
        m=copy.deepcopy(tree);m['/soc/fpga_bridge@ff400000']['bridge-enable']=b'';mutations.append(m)
        m=copy.deepcopy(tree);m['/soc/serial0@ffc02000']['status']=string('disabled');mutations.append(m)
        m=copy.deepcopy(tree);m['/reserved-memory/atlas16@30000000']['reg']=bytes(8);mutations.append(m)
        m=copy.deepcopy(tree);m['/soc/extra@ff200000']={'status':string('okay')};mutations.append(m)
        m=copy.deepcopy(tree);m['/chosen']['bootargs']=string('init=/bin/sh');mutations.append(m)
        for m in mutations:
            try:verify_tree(base,m)
            except ValueError:pass
            else:raise AssertionError('altered tree accepted')
        print('PASS exact compiled restricted DTB, 12 altered trees refused, reserve map preserved')
        print(report)
if __name__=='__main__':main()

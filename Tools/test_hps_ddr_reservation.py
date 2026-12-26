#!/usr/bin/env python3
"""Synthetic flattened-device-tree directory fixtures, not a Linux boot."""
from pathlib import Path
import json,sys,tempfile,subprocess,struct
ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'Tools/verify_hps_ddr_reservation.py'
def cells(*ns):return struct.pack('>'+len(ns)*'I',*ns)
def fixture(root,defect=None):
    root.mkdir();r=root/'reserved-memory';r.mkdir();m=root/'memory@0';m.mkdir();a=r/'atlas16@30000000';a.mkdir();o=root/'atlas16-ddr-owner';o.mkdir()
    def put(n,p,v): (n/p).write_bytes(v)
    width=2 if defect=='64bit' else 1
    put(root,'#address-cells',cells(width));put(root,'#size-cells',cells(width));put(r,'#address-cells',cells(width));put(r,'#size-cells',cells(width));put(r,'ranges',b'')
    def reg(b,s):return cells(b,s) if width==1 else cells(0,b,0,s)
    put(m,'device_type',b'memory\0');put(m,'reg',reg(0,0x40000000))
    put(a,'reg',reg(0x30000000,0x08000000));put(a,'no-map',b'');put(a,'phandle',cells(42));put(a,'compatible',b'natalnetwork,atlas16-ddr-window\0')
    put(o,'memory-region',cells(42));put(o,'compatible',b'natalnetwork,atlas16-ddr-owner\0')
    if defect=='no_map':(a/'no-map').unlink()
    if defect=='reusable':put(a,'reusable',b'')
    if defect=='cma':put(a,'linux,cma-default',b'')
    if defect=='wrong_size':put(a,'reg',reg(0x30000000,0x04000000))
    if defect=='outside':put(a,'reg',reg(0x3c000000,0x08000000))
    if defect=='unaligned':put(a,'reg',reg(0x30000001,0x08000000))
    if defect=='not_memory':put(m,'reg',reg(0,0x20000000))
    if defect=='translate':put(r,'ranges',cells(1))
    if defect=='overlap':
        b=r/'other@32000000';b.mkdir();put(b,'reg',reg(0x32000000,0x100000))
    if defect=='dynamic':
        b=r/'dynamic';b.mkdir();put(b,'size',cells(0x100000))
    if defect=='no_owner':(o/'memory-region').unlink()
    if defect=='double_owner':
        b=root/'dma';b.mkdir();put(b,'memory-region',cells(42))
    if defect=='duplicate':
        b=r/'duplicate@20000000';b.mkdir();put(b,'compatible',b'natalnetwork,atlas16-ddr-window\0');put(b,'reg',reg(0x20000000,0x08000000));put(b,'no-map',b'')
    if defect=='disabled':put(a,'status',b'disabled\0')
    if defect=='wrong_owner':put(o,'compatible',b'something,else\0')
    if defect=='zero_handle':put(a,'phandle',cells(0));put(o,'memory-region',cells(0))
    if defect=='other_handle':
        b=root/'other';b.mkdir();put(b,'phandle',cells(42))
    if defect=='truncated':put(a,'reg',b'\x00')
def main():
    defects=[None,'64bit','no_map','reusable','cma','wrong_size','outside','unaligned','not_memory','translate','overlap','dynamic','no_owner','double_owner','duplicate','disabled','wrong_owner','zero_handle','other_handle','truncated']
    with tempfile.TemporaryDirectory() as d:
        for i,defect in enumerate(defects):
            root=Path(d)/str(i);fixture(root,defect)
            result=subprocess.run([sys.executable,str(AUDIT),str(root)],capture_output=True,text=True)
            expected=defect in (None,'64bit');assert (result.returncode==0)==expected,(defect,result.stdout,result.stderr)
            if expected:
                output=json.loads(result.stdout);assert output['candidate_base_byte']==0x30000000 and output['candidate_base_line']==0x1800000 and output['size_bytes']==0x08000000 and output['physical_access_allowed'] is False
            else:assert 'FAIL' in result.stderr,(defect,result.stderr)
    print(f'PASS reservation review {len(defects)} synthetic fixture cases')
if __name__=='__main__':main()

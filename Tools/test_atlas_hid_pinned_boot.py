#!/usr/bin/env python3
"""Exact pinned image direct overlay CPU/DDR diagnostic, not ATB2 auth or physical boot."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from atlas_45mhz_profile import HID_BASE_PIN,HID_BOOT_PIN,HID_MARKER_PIN
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--rom',required=True,type=Path);p.add_argument('--ddr',action='store_true');p.add_argument('--version',action='store_true');p.add_argument('--desktop',action='store_true');p.add_argument('--frame-output',type=Path);p.add_argument('--experimental-coldclear',action='store_true');p.add_argument('--old-boot-marker',action='store_true');p.add_argument('--no-history',action='store_true',help='disable rolling trace only; retain four-state unknown-PC and all assertion checks');a=p.parse_args();assert not a.desktop or a.ddr and not a.old_boot_marker;assert not a.experimental_coldclear or a.desktop;assert not a.frame_output or a.desktop
 if a.frame_output:
  assert a.frame_output.parent.is_dir() and not a.frame_output.exists() and not a.frame_output.is_symlink()
 raw=a.rom.read_bytes();assert len(raw)==180224 and hashlib.sha256(raw).hexdigest()==(HID_BASE_PIN if a.old_boot_marker else HID_MARKER_PIN if a.experimental_coldclear else HID_BOOT_PIN)
 if a.experimental_coldclear:
  from atlas_hid_coldclear_experiment import coldclear
  raw=coldclear(raw)
  print("EXPERIMENTAL direct fixture only, NOT physical AFSM5 trust pin",hashlib.sha256(raw).hexdigest(),flush=True)
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 top='tb_atlas_hid_pinned_boot'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'image.hex';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  exe=d/'sim';alias=d/'hack_cpu.sv';cpu=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1;alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'));font=hw/'experimental/atlas_native12x21.hex'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,f'-P{top}.DDR={int(a.ddr)}',f'-P{top}.TRACE_HISTORY={int(not a.no_history)}',f'-P{top}.CLI={3 if a.frame_output else 2 if a.desktop else int(a.version)}',f'-P{top}.FONT_FILE="{font}"','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(hw/(top+'.sv')),str(hw/'tb_ddr_peer_sparse_model.sv'),str(hw/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(alias)],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe),f'+rom={rom}',*([f'+frame={a.frame_output.resolve()}'] if a.frame_output else [])],check=True,timeout=4200 if a.desktop else 1200)
  if a.frame_output:
   frame=a.frame_output.read_bytes();header=b'P6\n1280 720\n255\n'
   assert frame.startswith(header) and len(frame)==len(header)+1280*720*3
   print('PASS actual scanout PPM extent and SHA256',hashlib.sha256(frame).hexdigest(),flush=True)
if __name__=='__main__':main()

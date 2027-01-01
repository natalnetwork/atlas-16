"""Actual document ROM loader + exact profile pin + actual system top.
Icarus alias is simulation-only. Full typed program/readback, no physical board.
"""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_status import builds
ROOT=Path(__file__).resolve().parents[1]
PIN='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
OLD='9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b'
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--case',choices=('pinned','legacy','other-clock','old-hid-boot','old-coldclear'));p.add_argument('--lifetime',action='store_true');p.add_argument('--continuity',action='store_true');p.add_argument('--read-pipeline',action='store_true');p.add_argument('--sector-store',action='store_true');p.add_argument('--hid',action='store_true');p.add_argument('--experimental-coldclear',action='store_true');p.add_argument('--clock-profile-hz',type=int,choices=(45_000_000,50_000_000),default=50_000_000);a=p.parse_args()
 assert not a.hid or (a.continuity and a.clock_profile_hz==45_000_000)
 assert a.case!="old-hid-boot" or a.hid
 assert not (a.read_pipeline and a.sector_store),"pipelined read and sector-store profiles are mutually exclusive"
 assert not a.experimental_coldclear or (a.hid and a.sector_store),"experimental cold-clear requires exact sector-store HID profile"
 assert a.case!="old-coldclear" or a.experimental_coldclear
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 raw,_,_,_,_=build_rom(profile_source(a.font,True),**opts)
 prior,_,_=builds(a.font)
 assert hashlib.sha256(raw).hexdigest()==PIN and hashlib.sha256(prior).hexdigest()==OLD
 from atlas_45mhz_profile import retime_rom,physical_hid_rom
 candidate=retime_rom(raw);assert hashlib.sha256(candidate).hexdigest()=='32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9'
 selected,other=(candidate,raw) if a.clock_profile_hz==45_000_000 else (raw,candidate)
 if a.hid:selected=physical_hid_rom(candidate)
 old_hid=selected
 if a.experimental_coldclear:
  from atlas_hid_coldclear_experiment import coldclear,PIN as EXP_PIN
  from atlas_45mhz_profile import HID_BOOT_PIN
  selected=coldclear(selected)
  print("EXPERIMENTAL: isolated copied RTL pin only; production pin untouched",EXP_PIN,flush=True)
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_file_document_board_services'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';cpu=(hw/'hack_cpu.sv').read_text();assert cpu.count(old)==1
  alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb=hw/(top+'.sv');extra=[]
  if a.experimental_coldclear:
   for name in (top+'.sv','atlas_file_board_services.sv'):
    text=(hw/name).read_text();assert text.count(HID_BOOT_PIN)==1
    file=d/name;file.write_text(text.replace(HID_BOOT_PIN,EXP_PIN))
    if name==top+'.sv':tb=file
    else:extra.append(str(file))
  exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,f'-P{top}.LIFETIME={2 if a.continuity else int(a.lifetime)}',f'-P{top}.READ_PIPELINE={int(a.read_pipeline)}',f'-P{top}.SECTOR_STORE={int(a.sector_store)}',f'-P{top}.CLOCK_PROFILE_HZ={a.clock_profile_hz}',f'-P{top}.HID={int(a.hid)}',f'-P{top}.DDR={int(a.hid)}',f'-P{top}.FONT_FILE="{hw/'experimental/atlas_native12x21.hex'}"','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(tb),*extra,str(hw/'tb_ddr_peer_sparse_model.sv'),str(hw/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(alias)],check=True)
  for name,data in [('pinned',selected),('legacy',prior),('other-clock',other)]+([('old-hid-boot',candidate)] if a.hid else [])+([('old-coldclear',old_hid)] if a.experimental_coldclear else []):
   if a.case and a.case!=name:continue
   image=d/(name+'.hex');image.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',data)))
   sha=hashlib.sha256(data).hexdigest();print('Running actual exact typed ROM readback',name,sha,flush=True)
   subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe),f'+rom={image}',f'+digest={sha}',*(['+wrong'] if name!='pinned' else [])],check=True,timeout=1800 if a.hid else 600)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Actual 720p display/DDR/HID bench for synthetic-only tail rendering.

Uses isolated testbench injections solely at fixed proof-witness PCs.
No released image, no physical access. Verilator is randomized two-state.
"""
import argparse,hashlib,os,re,struct,subprocess
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from test_atlas_native_desktop_verilator import terminal_input,writer_edited_frame,ROM_SITES,CONTEXT,SHARED_DISK_SHA
from atlasfs import build_image
from package_atlas_native_boot_disk import content
ROOT=Path(__file__).resolve().parents[1]
PIN='2344d3a9f7336629359df2a3afc5a891e76c27e0b19d88889f8c1fb4ec2bf60f'
def sha(a):return hashlib.sha256(a).hexdigest()
def replace(src,old,new):
 if src.count(old)!=1:raise ValueError('fixture predecessor drift: '+old[:100])
 return src.replace(old,new,1)
def source_image():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True,writer_tail_blit_trial_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags);assert sha(raw)==PIN
 words=list(struct.unpack('<90112H',raw))
 def loc(name):
  page,pc=l[name];return pc+(page or 0)*8192
 for oldpos,name,delta in ((1170,'KERNEL_START',16),(6011,'SHELL_BEEP',50),(65877,'DOS2K_IRQ_OK',12),(68270,'DOS2O_IRQ_OK',12)):
  old,new,context=ROM_SITES[oldpos];p=loc(name)+delta
  assert tuple(words[p:p+len(context)])==context and words[p]==old
  words[p]=new
 p=loc('DESKTOP_AUTO_BOOT')+1
 assert tuple(words[p-1:p+9])==(14463,0xfc10,0xea88,23130,0xe4d0,l['KEY_POLL'][1],0xe305,25729,0xfc10,1)
 words[p]=0xea90;assert tuple(words[:len(CONTEXT)])==CONTEXT;words[9]=16384
 return struct.pack('<90112H',*words),l
def fixture(out,l):
 src=(ROOT/'Hardware/tb_atlas_hid_pinned_boot.sv').read_text()
 src=replace(src,'module tb_atlas_hid_pinned_boot #','module tb_atlas_writer_tail_720p #')
 src=replace(src,' integer text_mode_writes=0;',f''' integer text_mode_writes=0;
 integer trial_phase=0,pair_hits=0,tail_hits=0;reg [3:0] post_hits=0;
 wire disable_tail=$test$plusargs("disable_tail");
 // Deliberate test-only reservation witnesses. No production boot
 // path can receive these values; no insertion of framebuffer content.
 always @(negedge clk)if(!hold&&!dut.rst&&trial_phase>=1&&trial_phase<=3&&dut.cpu_retire)begin
   if(dut.OVERLAY_SELECTED_PAGE==4&&dut.cpu_pc==15'{ 'd'+str(l['WR_RENDER_FRAME_OBSERVED'][1])}&&!post_hits[trial_phase])begin
     ck(dut.ram_inst.ram[6001]===0&&dut.ram_inst.ram[6002]===0&&dut.ram_inst.ram[6003]===0,"post reserve initially cleared");
     dut.ram_inst.ram[6001]=16'h5b22;dut.ram_inst.ram[6002]=16'ha4dd;dut.ram_inst.ram[6003]=dut.ram_inst.ram[3610];post_hits[trial_phase]=1;
   end
   if(!disable_tail&&trial_phase==3&&dut.OVERLAY_SELECTED_PAGE==2&&dut.cpu_pc==15'd{l['WR_PAIR_QUERY_FIXTURE'][1]}&&pair_hits==0)begin
     ck(dut.ram_inst.ram[6006]===0&&dut.ram_inst.ram[6007]===0&&dut.ram_inst.ram[6008]===0,"pre reserve initially cleared");
     ck(dut.ram_inst.ram[13806]===3,"verified synthetic pair before draw");
     dut.ram_inst.ram[6006]=16'h5b23;dut.ram_inst.ram[6007]=16'ha4dc;dut.ram_inst.ram[6008]=dut.ram_inst.ram[3610];pair_hits++;
   end
   if(dut.OVERLAY_SELECTED_PAGE==2&&dut.cpu_pc==15'd{l['WR_TAIL_DRAW_DONE'][1]})begin
     ck(trial_phase==3&&dut.ram_inst.ram[13744]===1&&dut.ram_inst.ram[13721]!==dut.ram_inst.ram[13722],"actual completed back-tail draw before present");tail_hits++;
   end
 end
 ''')
 src=replace(src,'if(CLI==10||CLI==11)begin:writer_key','if(CLI==12)begin:writer_key')
 src=replace(src,'for(integer key_index=0;key_index<(CLI==11?2:1);key_index++)begin','for(integer key_index=0;key_index<3;key_index++)begin')
 src=replace(src,'initial_retired=retired;initial_time=$time;original_owner=dut.ram_inst.ram[3610];','trial_phase=key_index+1;initial_retired=retired;initial_time=$time;original_owner=dut.ram_inst.ram[3610];')
 src=replace(src,"sample_key(key_index==0?16'd65:16'd84);","sample_key(key_index==0?16'd65:key_index==1?16'd84:16'd76);")
 src=replace(src,'else $display("NATIVE WRITER KEY2 retired=%0d elapsed_ns=%0d",retired-initial_retired,$time-initial_time);','else if(key_index==1)$display("NATIVE WRITER KEY2 retired=%0d elapsed_ns=%0d",retired-initial_retired,$time-initial_time);else $display("NATIVE WRITER KEY3 retired=%0d elapsed_ns=%0d",retired-initial_retired,$time-initial_time);')
 src=replace(src,'capture_frame(3+key_index);prior_front=dut.ram_inst.ram[13722];','capture_frame(3+key_index);prior_front=dut.ram_inst.ram[13722];\n   ck(dut.ram_inst.ram[13804]===16\'(key_index+1)&&dut.ram_inst.ram[13812]===0,"actual synthetic receipt generation");')
 src=replace(src,'   4:if(!$value$plusargs("edited2=%s",frame_path))$fatal(1,"missing second edited frame path");','   4:if(!$value$plusargs("edited2=%s",frame_path))$fatal(1,"missing second edited frame path");\n   5:if(!$value$plusargs("edited3=%s",frame_path))$fatal(1,"missing third edited frame path");')
 src=replace(src,'if(CLI==10||CLI==11)test_direct_app(390,"Writer",16\'d2);','if(CLI==12)begin test_direct_app(390,"Writer",16\'d2);ck(post_hits===4\'b1110&&pair_hits==(disable_tail?0:1)&&tail_hits==(disable_tail?0:1),"exact synthetic proof count");$display("PASS tail fixture post=%b pre=%d tail=%d disabled=%d",post_hits,pair_hits,tail_hits,disable_tail);end')
 # No stale numeric guard tracing; all other testbench behavior preserved.
 src=replace(src,"if(CLI>=2&&dut.cpu_retire&&dut.cpu_pc>=15'h2a66&&dut.cpu_pc<=15'h2b06)begin","if(1'b0)begin")
 p=out/'tb_atlas_writer_tail_720p.sv';p.write_text(src);return p
def compile(root,out,l):
 hw=ROOT/'Hardware';env=dict(os.environ,VERILATOR_ROOT=str(root/'share/verilator'),PATH=str(root/'bin')+':'+os.environ['PATH'])
 alias=out/'atlas_native_doc_witness_cdc.sv';source=(hw/alias.name).read_text();assert source.count(')) mailbox(')==1;alias.write_text(source.replace(')) mailbox(', ')) mailbox_inst('))
 tb=fixture(out,l);top='tb_atlas_writer_tail_720p'
 cmd=[str(root/'bin/verilator'),'--binary','--timing','--top-module',top,'-GDDR=1','-GCLI=12',f'-GFONT_FILE="{hw}/experimental/atlas_native12x21.hex"','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'+libext+.sv','-Wno-fatal','--x-initial','unique','--x-assign','unique','-j','4','--Mdir',str(out/'build'),str(tb),*[str(hw/x) for x in ('tb_ddr_peer_sparse_model.sv','atlas16_top.sv','atlas_file_guest_mmio.sv','hack_cpu.sv')],str(alias)]
 with (out/'build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,env=env,check=True,timeout=240)
 return out/'build'/('V'+top)
def run(exe,out,raw,disable=False):
 out.mkdir(parents=True,exist_ok=True)
 data=out/'rom.hex';data.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
 disk=build_image(content(FONT));assert sha(disk)==SHARED_DISK_SHA
 dp=out/'disk.hex';dp.write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(disk)//2}H',disk)))
 names=('frame','modal','edited','edited2','edited3','restore')
 with (out/'run.log').open('w') as log:
  print('synthetic only randomized TWO-STATE ROM',sha(raw),'disable_tail',disable,file=log,flush=True)
  args=[str(exe),f'+rom={data}',f'+disk={dp}',*[f'+{n}={out/n}.ppm' for n in names],'+verilator+rand+reset+2','+verilator+seed+991']
  if disable:args+=['+disable_tail']
  subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1200)
 _,desk,writer=terminal_input('writer');expected=[desk,writer,writer_edited_frame((65,)),writer_edited_frame((65,84)),writer_edited_frame((65,84,76)),desk]
 for n,im in zip(names,expected):assert (out/(n+'.ppm')).read_bytes()==im,n
 text=(out/'run.log').read_text();assert 'PASS tail fixture' in text and 'PASS exact ROM boot DDR=1' in text
 print('PASS 6 complete exact 720p frames',disable,[sha(im) for im in expected],flush=True)
 metrics=re.findall(r'^NATIVE WRITER KEY[23]? retired=([0-9]+) elapsed_ns=([0-9]+)$',text,re.M);assert len(metrics)==3;print('PERF',disable,metrics,flush=True)
def compare(out):
 a,b=out/'accelerated',out/'baseline'
 for n in ('rom.hex','disk.hex','frame.ppm','modal.ppm','edited.ppm','edited2.ppm','edited3.ppm','restore.ppm'):
  assert (a/n).read_bytes()==(b/n).read_bytes(),n
 metrics=[]
 for d,enabled in ((a,True),(b,False)):
  text=(d/'run.log').read_text();assert 'PASS exact ROM boot DDR=1' in text
  assert re.search(r'PASS tail fixture post=1110 pre=\s*'+('1' if enabled else '0')+r' tail=\s*'+('1' if enabled else '0'),text)
  q=re.findall(r'^NATIVE WRITER KEY[23]? retired=([0-9]+) elapsed_ns=([0-9]+)$',text,re.M);assert len(q)==3
  metrics.append([tuple(map(int,v)) for v in q])
 fast,base=metrics;assert fast[:2]==base[:2]
 assert fast[2][0]<base[2][0]*0.5 and fast[2][1]<base[2][1]*0.5
 print('PASS equal ROM/disk/6 frames and exact first two key timings; third baseline/fast',base[2],fast[2],flush=True)
 print('MODELED speedup',base[2][1]/fast[2][1],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator-root',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse',action='store_true');p.add_argument('--disable-tail',action='store_true');p.add_argument('--compare',action='store_true');a=p.parse_args()
 if a.compare:compare(a.out)
 else:
  assert a.verilator_root
  a.out.mkdir(parents=True,exist_ok=True);raw,l=source_image();exe=a.out/'build/Vtb_atlas_writer_tail_720p' if a.reuse else compile(a.verilator_root,a.out,l)
  run(exe,a.out/('baseline' if a.disable_tail else 'accelerated'),raw,a.disable_tail)

#!/usr/bin/env python3
"""Bounded audit of the proposed Writer receipt bank, not an allocation.

Known fixed extents + actual functional guest accesses for the exact
experimental GUI image + real bank-window capability test. Arbitrary
Hack+ code can select the proposed bank, so this is not isolation.
"""
import argparse,collections,hashlib,json,subprocess,tempfile
from pathlib import Path
from package_atlas_native_boot_disk import content,GUI_PIN
from test_atlas_protected_app_errors import Native,FONT,FLAGS,profile_source,build_rom,frame,import_font,build_image
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr
from test_atlas_protected_terminal_modal import expected_frame
from test_atlas_graphics_execute import A,B,SPAN
from atlas_app import AppMachine,GUI
ROOT=Path(__file__).resolve().parents[1]
BANK_WORDS=4096;CANDIDATE=222;BASE=CANDIDATE*BANK_WORDS
# Explicit fixed software state ranges, not a general external allocator.
REGIONS=((0,SPAN,'reset scanout'),(A,A+SPAN,'surface A'),(B,B+SPAN,'surface B'),(0xc0000,0xc0080,'cursor tile'),(208*BANK_WORDS,220*BANK_WORDS,'existing application/font/DOS candidate banks'),(220*BANK_WORDS,222*BANK_WORDS,'separate candidate window descriptor banks'))
def permitted(word):return any(lo<=word<hi for lo,hi,_ in REGIONS)
class Trace(Native):
 def __init__(self,*args):
  super().__init__(*args);self.read_banks=collections.Counter();self.write_banks=collections.Counter();self.selects=collections.Counter();self.bounds={}
 def access(self,a,wr):
  b=self.bank&0x3fff;n=a-28672
  assert permitted(b*BANK_WORDS+n) and b!=CANDIDATE,('out-of-scope access',self.pc,b,n,wr)
  (self.write_banks if wr else self.read_banks)[b]+=1
  lo,hi=self.bounds.get(b,(4095,0));self.bounds[b]=(min(lo,n),max(hi,n))
 def read(self,a):
  a&=32767
  if 28672<=a<=32767:self.access(a,False)
  return super().read(a)
 def write(self,a,v):
  a&=32767
  if a==0x6430:self.selects[v&0x3fff]+=1
  if 28672<=a<=32767:self.access(a,True)
  return super().write(a,v)

def check_regions():
 m=json.loads((ROOT/'Spec/memory_map.json').read_text())['external_memory'];assert m['window_words']==BANK_WORDS and m['bank_count']==16384
 assert BASE==0xde000 and BASE+BANK_WORDS<=m['capacity_words']
 assert SPAN==204960 and (A,B)==(0x40000,0x80000)
 for i,(lo,hi,name) in enumerate(REGIONS):
  assert 0<=lo<hi<=m['capacity_words'] and (hi<=BASE or lo>=BASE+BANK_WORDS),name
  for l,h,n in REGIONS[:i]:assert hi<=l or lo>=h,(n,name)

def trace():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,_,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()==GUI_PIN
 font=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files);results=[]
 for origin,(name,x,writer) in enumerate((('EDIT.ATX',260,False),('WRITER.ATX',390,True),('CALC.ATX',500,False)),1):
  m=Trace(raw,l,disk,font);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.click(x,300);m.until_app();app=AppMachine(files[name],GUI,editor_services=writer,editor_open=writer)
  def exact():assert m.ram[14109]==origin and frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font,view_pitch=14 if writer else 16)
  exact()
  if writer:
   for k in (65,84,8):
    m.keyboard=k;m.poll();m.keyboard=0
    for _ in range(25000):
     m.poll()
     if m.ram[155]==14 and m.ram[2785]==1:break
    else:raise AssertionError('writer event timeout')
    app.key(k);exact()
  m.close_app();assert frame(m)==expected_frame()[0]
  assert all(permitted(a) for a in m.writes) and CANDIDATE not in m.selects
  report=dict(app=name,retirements=m.steps,window_reads=sum(m.read_banks.values()),window_writes=sum(m.write_banks.values()),window_banks=sorted(m.bounds),logical_render_word_count=len(m.writes),selected_candidate=False)
  print('PASS exact observed guest bank scope',json.dumps(report,sort_keys=True),flush=True);results.append(report)
 return results

def generic_access(iv):
 hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';fixture=(hw/'tb_bank_window.sv').read_text()
 # Explicit demonstration: proposed bank is not a hardware protection
 # boundary. Existing ordinary BANK_CTRL can clear software WP again.
 anchor='        // Exercise all 16,384 bank numbers; distinct offsets chosen by bank.'
 probe='''        local_op(16'h6430,1,16'h00de,0,0);
        external_op(14'd222,12'h000,1,16'hcafe,0,1,1);
        external_op(14'd222,12'hfff,1,16'hbeef,0,0,0);
        local_op(16'h6430,1,16'h40de,0,0);
        local_op(16'h7000,1,16'h1234,0,0);
        external_op(14'd222,12'h000,0,0,0,0,0);
        local_op(16'h6430,1,16'h00de,0,0);
        external_op(14'd222,12'h000,1,16'hface,0,0,0);
        $display("PASS proposed bank222 is ordinary selectable memory, not exclusive authority");
'''
 assert fixture.count(anchor)==1
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);tb=d/'tb.sv';tb.write_text(fixture.replace(anchor,probe+anchor));exe=d/'test'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_bank_window','-o',str(exe),str(hw/'atlas_bank_window.sv'),str(tb)],check=True)
  log=subprocess.check_output([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],text=True,timeout=60)
  assert 'PASS proposed bank222 is ordinary selectable memory' in log and 'PASS bank window:' in log;print(log,end='')
 return log

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--out',type=Path);a=p.parse_args();check_regions();samples=trace();rtl=generic_access(a.iverilog_root.resolve())
 report=dict(rom_sha256=GUI_PIN,proposed_bank=CANDIDATE,word_range=[BASE,BASE+BANK_WORDS-1],fixed_ranges=REGIONS,observations=samples,rtl=[line for line in rtl.splitlines() if line.startswith("PASS ")],exclusive_allocation_proven=False)
 if a.out:
  with a.out.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print('PASS bounded non-overlap/trace audit; bank222 remains an unallocated proposal, no hardware authority')
if __name__=='__main__':main()

"""Explicit cold Writer identity gate in actual linked DOS2aa source.
No guest ABI/capture provider; fixture invokes fixed trusted entry only.
"""
import argparse,hashlib,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_stage import CPU
from atlas_native_writer_identity import expected_image
from atlas_edit_app import editor_image
from atlas_native_writer_gate import BASE,RESULT,OWN,MODE,BANK
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE

def harness(raw,rom,labels):
 m=CPU(rom,labels);m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(raw);m.ram[9664]=1;m.ram[3611]=7
 # The same public filename is supplied even for the wrong image.
 # Current Writer START uses SYS41 only in the actual Writer/Editor launch context.
 m.ram[93]=10;m.ram[94:99]=struct.unpack('<5H',b'WRITER.ATX')
 m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
 s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
 assert s=='SHELL_APP_STARTED' and m.ram[2804]==1 and m.ram[3610]==8 and m.ram[2806]==1,(s,m.ram[2804],m.sel,m.ram[3610],m.ram[9905])
 m.ram[3527]=8;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
 s,_=m.execute('SHELL_APP_RENDER_OK',('KEY_POLL','DOS2R_LOADER_TRAP'));assert s=='KEY_POLL' and m.ram[155]==14
 m.ram[24]=1;m.ram[156]=0;m.ram[25]=65
 return m

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True)
 src=profile_source(a.font,True);base,_,bl,bb,_=build_rom(src,**opts);assert hashlib.sha256(base).hexdigest()==BASE
 raw,_,l,b,_=build_rom(src,**opts,writer_identity_candidate=True);rom=struct.unpack('<90112H',raw);old=struct.unpack('<90112H',base)
 # The old executable instructions remain identical at their offsets; only
 # the appended common gates shift existing linker-generated stubs, which
 # are compared by actual launch+event retirements below.
 cases=[('genuine',expected_image(),None,1),('similar-old',editor_image(writer=True,seeded=True),None,0),('unseeded',editor_image(writer=True),None,0)]
 for index in (0,7,12,100,511,1024,1479):cases.append((f'code-word-{index}',expected_image(),(14752+index,None),0))
 for name,addr,value in [('owner',3527,9),('high',3611,9),('mode',3529,2),('phase',155,13),('classic',20,1),('grant',3254,0),('pending',3639,1),('stage',3640,2),('basic',9926,1),('gate',3526,2),('bank',2806,2),('stale-temp',RESULT,1)]:cases.append((name,expected_image(),(addr,value),None))
 for name,image,alter,want in cases:
  m=harness(image,rom,l)
  if alter:
   addr,val=alter;m.ram[addr]=m.ram[addr]^1 if val is None else val
  oldsel=m.sel;oldbank=m.data_sel;oldcode=m.ram[14752:16384];oldstate={b:m.banks[b][:] for b in (208,209,210,211,212)}
  ret,n=m.execute('WRITER_GATE_ENTRY',('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'))
  assert (ret=='WRITER_GATE_STOP' if want is None else ret=='WRITER_GATE_DONE'),(name,ret,n,m.ram[RESULT])
  assert m.ram[14752:16384]==oldcode and m.banks==oldstate and m.data_sel==oldbank,(name,'identity modified source')
  if want is not None:
   assert m.d==want and m.sel==oldsel and all(m.ram[x]==0 for x in (GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK)),(name,m.d,m.sel,oldsel)
  else:assert m.ram[RESULT]==0
  print('PASS linked Writer identity',name,ret,n,flush=True)
 # Actual ordinary START/KEY/RENDER paired between exact predecessor and
 # new candidate; no direct proof call in the new event path.
 for image in (expected_image(),editor_image(writer=True)):
  x=harness(image,old,bl);y=harness(image,rom,l)
  assert x.steps==y.steps
  for key in (65,66,8,10,67,68):
   pair=[]
   for m in (x,y):
    m.ram[24]+=1;m.ram[25]=key;ret,steps=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','FAIL'))
    assert ret=='SHELL_APP_KEY_DONE' and m.ram[2804]==1
    r,render=m.execute('SHELL_APP_RENDER_OK',('KEY_POLL','DOS2R_LOADER_TRAP','FAIL'));assert r=='KEY_POLL'
    pair.append((steps,render))
   assert pair[0]==pair[1] and x.ram[2806]==y.ram[2806] and x.banks==y.banks
 print('PASS 12 normal key/render pairs exact retirements and full bank state; common',bb['common_linked_words'],b['common_linked_words'],'page6',bb['page6_words'],b['page6_words'],'candidate',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()

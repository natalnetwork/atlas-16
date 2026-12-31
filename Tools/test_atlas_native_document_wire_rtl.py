"""Exact linked native sender on real synchronous CPU and bank RTL,
real guest frontend, real grant echo and AFSB transport, actual retired
scope witness. Host replies are independent reference vectors; entry
committed model state and trusted grant/ROM pins are fixtures.
"""
import argparse,hashlib,struct,subprocess,tempfile,zlib
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import edit
from atlas_native_writer_identity import expected_image
from test_atlas_native_doc_wire import frame
from test_atlas_file_rpc import Ingress
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 raw,_,l,b,_=build_rom(profile_source(a.font,True),**opts);assert hashlib.sha256(raw).hexdigest()=='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7';rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);(t/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
  def row(data):return ' '.join(f'{w:04x}' for w in data)+'\n'
  boot=0x1111222233334444;lease=0x5555666677778888;g=Ingress(boot,lease,8)
  cases=[(0,b'Atlas16 RTL'),(1,b'bad reply')]
  with (t/'vectors').open('w') as f:
   f.write(f'{len(cases)}\n')
   for kind,text in cases:
    m=harness(expected_image(),rom,l)
    for k in text:edit(m,k)
    bank=m.ram[2806];mode=m.ram[2805];flags=mode+4*bank;state=m.banks[208+bank];assert state[0]==len(text) and bytes(state[64:64+len(text)])==text
    blocks=text.ljust(1024,b'\0');frames=[];replies=[]
    for j in range(3):
     op=1 if j<2 else 2;frames.append(frame(g,1,1,flags,len(text),512*j,blocks[j*512:(j+1)*512] if j<2 else bytes(512),op))
     r=struct.pack('<4sBBHQIHBBIIIQI32s40s',b'ADR1',1,op,0,boot,1,8,j+1,flags,1,min(1024,512*(j+1)),len(text),1,2,bytes(32) if j==0 else hashlib.sha256(text).digest(),bytes(40))
     r+=struct.pack('<I',zlib.crc32(r))
     if kind==1 and j==1:r=r[:-1]+bytes([r[-1]^1])
     replies.append(r)
    f.write(f'{kind} {m.sel} {bank} {mode} {len(text)}\n'+row(m.ram)+row(m.banks[208])+row(m.banks[209])+row(struct.unpack('<846H',b''.join(frames)))+row(struct.unpack('<186H',b''.join(replies))))
  tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_native_document_wire_rtl'
  subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s',top,'-o',str(t/'tb'),*(str(hw/f) for f in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_doc_wire_scope.sv',top+'.sv'))],check=True)
  args=[str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vectors"}',*(f'+{a}={l[label][1]}' for a,label in [('entry','WRITER_GATE_ENTRY'),('done','WRITER_GATE_DONE'),('stop','WRITER_GATE_STOP'),('timer','TIMER_ISR')])]
  r=subprocess.run(args,capture_output=True,text=True,timeout=240);print(r.stdout,r.stderr,sep='\n');assert r.returncode==0
 print('PASS exact linked ROM actual CPU/guest frontend, scope witness and real transport; reference host frames and launch/grant fixtures')
if __name__=='__main__':main()

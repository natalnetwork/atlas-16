"""Real CPU/guest-AFSB wire v2 with actual cold-source fixture.
Reference host frames independent of native assembler; no physical witness
or production memory allocation. Model state from actual native events.
"""
import argparse,hashlib,struct,subprocess,tempfile,zlib
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass,assembled,STATE_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,MODE
from test_atx3_banked import BankNative
from atlas_native_office_identity import expected_image
from test_atlas_office_projection_store import samples
from test_atlas_office_wire import frame
from test_atlas_file_rpc import Ingress

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--restore-dir',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--profile',choices=('sheet','db','db2','all'),default='all');p.add_argument('--case',type=int,choices=range(5));p.add_argument('--mutation',choices=('drop-offset','drop-release-digest','drop-scrub-readback'));p.add_argument('--compact',action='store_true');a=p.parse_args()
    from atlas_native_office_wire import source
    r,l=assembled();cases=[]
    g=Ingress(0x1111222233334444,0x5555666677778888,77)
    for profile,(name,img,state,payload,kind) in zip(('sheet','db','db2'),samples((a.sheet,a.db,a.db2))):
        if a.profile not in ('all',profile):continue
        pnum=('sheet','db','db2').index(profile)+1
        assert img==expected_image(profile)
        restore=(a.restore_dir/(profile+'.state')).read_bytes()
        words=struct.unpack('<'+'H'*(len(restore)//2),restore);n=BankNative(r,l,img);app=AppMachine(img,TEXT);n.event(START,TEXT,0,1,app)
        # Reference original native event path renders the actual decoded
        # state from C; test earlier proves the independent restore wrapper.
        active=n.m.ram[2806];n.m.banks[STATE_BANKS[active]][:len(words)]=words;app._locals=words[:64];app._memory=words[64:];app.switch(GUI);n.event(MODE,GUI,0,1,app)
        active=n.m.ram[2806];mode=n.m.ram[2805];flags=mode+4*active
        actual=n.m.banks[STATE_BANKS[active]][:len(words)]
        witness=img+struct.pack('<'+'H'*len(words),*([0]*70+actual[70:]))
        assert witness==img+state
        local=n.m.ram[:]
        for i in range(3732,3852):local[i]=0
        local[155]=14;local[3527]=77;local[3529]=mode;local[3610]=local[3611]=77
        local[3733]=7;local[3734]=0;local[3774]=5;local[3782]=pnum
        digest=hashlib.sha256(payload).digest();total=len(witness)
        frames=[];replies=[]
        for j,off in enumerate(range(0,total,512)):
            part=witness[off:off+512];done=off+len(part)==total;frames.append(frame(g,3,7,flags,total,off,6,6,pnum,part))
            q=struct.pack('<4sBBHQIHBBIIIQI32sHHBBB33s',b'ADR1',2,1,0,g.boot,3,77,2 if done else 1,flags,7,off+len(part),total,1,2,
                          digest if done else bytes(32),6,6,pnum,kind if done else 0,len(payload) if done else 0,bytes(33))
            replies.append(q+struct.pack('<I',zlib.crc32(q)))
        frames.append(frame(g,3,7,flags,total,total,6,6,pnum,b'',2))
        q=struct.pack('<4sBBHQIHBBIIIQI32sHHBBB33s',b'ADR1',2,2,0,g.boot,3,77,3,flags,7,total,total,1,2,digest,6,6,pnum,kind,len(payload),bytes(33))
        replies.append(q+struct.pack('<I',zlib.crc32(q)))
        cases.append((0,10,active,len(words),local,n.m.banks[208],n.m.banks[209],frames,replies))
        if profile=='db':
            for kind,num,idx,recrc in ((1,3,122,False),(2,2,28,True),(3,10,48,True)):
                bad=list(replies);x=bytearray(bad[num-1]);x[idx]^=1
                if recrc:x[120:]=struct.pack('<I',zlib.crc32(x[:120]))
                bad[num-1]=bytes(x);cases.append((kind,num,active,len(words),local,n.m.banks[208],n.m.banks[209],frames,bad))
            cases.append((4,9,active,len(words),local,n.m.banks[208],n.m.banks[209],frames,replies))
    if a.case is not None:cases=[c for c in cases if c[0]==a.case]
    assert cases
    asm=['@17767','D=A','@BANK_CTRL','M=D','@OFFW_ENTRY','0;JMP']+source(a.mutation,compact=a.compact).splitlines()+['(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(w,2) for w in second_pass(asm,sym)];assert sym==labels
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        with (t/'vec').open('w') as f:
            f.write(f'{len(cases)}\n')
            for kind,num,bank,size,ram,b0,b1,frames,replies in cases:
                f.write(f'{kind} {num} {bank} {size}\n'+hw(ram)+hw(b0)+hw(b1))
                f.write(hw(struct.unpack('<2820H',b''.join(frames)))+hw(struct.unpack('<620H',b''.join(replies))))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware'
        files=('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_wire_scope.sv','tb_native_office_wire_rtl.sv')
        params={'P_ENTRY':'OFFW_ENTRY','P_DONE':'OFFW_SUCCESS','P_STOP':'OFFW_STOP','P_TX_START':'OFFW_TX_BEGIN','P_TX_END':'OFFW_TX_END','P_FAIL':'OFFW_FAIL','P_ECHO_START':'OFFW_ECHO_BEGIN','P_ECHO_END':'OFFW_ECHO_END','P_SCRUB_START':'OFFW_SCRUB_BEGIN','P_SCRUB_READ':'OFFW_SCRUB_READ','P_SCRUB_END':'OFFW_SCRUB_END'}
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_office_wire_rtl',*(f'-Ptb_native_office_wire_rtl.{k}={labels[v]}' for k,v in params.items()),*(['-Ptb_native_office_wire_rtl.P_CHUNK_START=5650','-Ptb_native_office_wire_rtl.P_STAGE_END=6012'] if a.compact else []),'-o',str(t/'tb'),*(str(h/f) for f in files)],check=True)
        args=[str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vec"}',*(f'+{arg}={labels[name]}' for arg,name in [('entry','OFFW_ENTRY'),('done','OFFW_SUCCESS'),('stop','OFFW_STOP'),('tx_start','OFFW_TX_BEGIN'),('tx_end','OFFW_TX_END'),('fail','OFFW_FAIL'),('echo_start','OFFW_ECHO_BEGIN'),('echo_end','OFFW_ECHO_END'),('scrub_begin','OFFW_SCRUB_BEGIN')])]
        q=subprocess.run(args,capture_output=True,text=True,timeout=900);print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print('PASS actual native Office wire cases',len(cases),'isolated wire routine words',labels['RETURN']-labels['OFFW_ENTRY'])
if __name__=='__main__':main()

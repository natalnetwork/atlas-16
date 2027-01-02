"""Integrated isolated CPU/bridge/committed state -> private stream fixture.
Actual loader/event entry freeze checks; no claim of production scheduler,
interrupt, memory master, HPS transport, addresses or physical authority.
"""
import argparse,struct,subprocess,tempfile,hashlib
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass,assembled,STATE_BANKS,FRAME_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from test_atx3_banked import BankNative
from atlas_native_office_identity import expected_image,PROFILES

def modify_tb(s,mutation=None,shared=False):
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    once('integer snapshot_pc,snapshot_end_pc,','integer send_pc,thaw_pc,frozen_writes,frozen_reads,off,num,x,raw_stream,prior_phase; reg [1023:0] rawfile; reg [15:0] expected_code[0:2047];\n  integer snapshot_pc,snapshot_end_pc,')
    once('if(SNAPSHOT_TEST && (!$value$plusargs("snapshot_pc=%d",snapshot_pc)||!$value$plusargs("snapshot_end_pc=%d",snapshot_end_pc)))$fatal(1,"missing snapshot entry");','''if(SNAPSHOT_TEST && (!$value$plusargs("snapshot_pc=%d",snapshot_pc)||!$value$plusargs("snapshot_end_pc=%d",snapshot_end_pc)||!$value$plusargs("send_pc=%d",send_pc)||!$value$plusargs("thaw_pc=%d",thaw_pc)||!$value$plusargs("stream=%s",rawfile)))$fatal(1,"missing snapshot entry");
    raw_stream=$fopen(rawfile,"w");if(!raw_stream)$fatal;''')
    once('localram[4096+j]=wordval;end','localram[4096+j]=wordval;expected_code[j]=wordval;end')
    once('localram[20]=2;localram[44]=12;', '''for(j=3760;j<=3785;j=j+1)localram[j]=0;
      localram[3732]=0;localram[20]=2;localram[44]=12;''')
    once('localram[3732]=1;localram[3733]=k+1;','localram[3732]=0;localram[3733]=k+1;')
    once('if(SNAPSHOT_COLD && snapshot_exec && (mw || banknum!=208+active || !window.write_protect))','if(SNAPSHOT_COLD && snapshot_exec && (mw || banknum!=208+active || !window.write_protect || ma[11:0]<70 || ma[11:0]>=64+mem))')
    once('ma[11:0]==64);','ma[11:0]==70);')
    once('(SNAPSHOT_TEST && addr==3735) ||','(SNAPSHOT_TEST && (addr==3735||addr==3780||addr==3781||(localram[3780]==1&&addr==2784))) ||')
    once('(addr>=3732&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=256&&addr<=1343)', '(addr>=3732&&addr<=3781)||code_address(addr)||(addr>=5500&&addr<=6011)')
    once('if(!((snapshot_exec && ((addr>=3738&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=5500&&addr<=6011)))','if(!((addr==3781)||(snapshot_exec && ((addr>=3732&&addr<=3781)||(addr>=5500&&addr<=6267)))')
    once('if(retired-event_retires_before!=event_retires_expected)', 'if(retired-event_retires_before!=event_retires_expected+'+('0' if mutation=='drop-event' else '4')+')')
    once('ordinary event retirements unchanged','ordinary event retirements matched exact guard overhead')
    once('localram[3739]!==external[bank*4096]','localram[3739]!==64+mem')
    once('active=bank;localram[143]=snapshot_pc;\n            if(snapshot_capture==3)inject=2;', """active=bank;localram[143]=snapshot_pc;
            if(snapshot_capture==1)begin
              frozen_writes=writes;frozen_reads=reads;
              localram[3738]=1;run;
              if(localram[3781]!==2||localram[3780]!==0||localram[3738]!==1||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"stale projection adopted");
              localram[3738]=0;prior_phase=localram[3765];localram[3765]=1;run;
              if(localram[3781]!==2||localram[3780]!==0||localram[3765]!==1||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"stale active session adopted");
              localram[3765]=prior_phase;
              localram[14760]=16'(mem+1);run;
              if(localram[3781]!==0||localram[3780]!==0||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"wrong executable shape admitted");
              localram[14760]=16'(mem);
            end
            if(snapshot_capture==3)inject=2;""")
    once('if(localram[3738]!==0)$fatal(1,"failed cold capture published marker");','if(localram[3738]!==0||localram[3776]!==0||localram[3780]!==1)$fatal(1,"failed cold capture published marker/unlocked");')

    once('''            snapshot_count=snapshot_count+1;
          end else if(SNAPSHOT_COLD && snapshot_capture==3)begin''','''            snapshot_count=snapshot_count+1;
            if(localram[3780]!==1||localram[3732]!==1||localram[3781]!==1)$fatal(1,"freeze not owned");
            // Prove both actual entry points refuse while frozen.
            frozen_writes=writes;frozen_reads=reads;
            localram[143]=load_pc;run;
            if(localram[3781]!==2||localram[2785]!==1||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"frozen loader ran");
            localram[143]=event_pc;run;
            if(localram[3781]!==2||localram[2804]!==1||localram[2805]!==mode||localram[2806]!==bank||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"frozen event ran");
            for(x=0;x<n;x++)if((x<1632?localram[14752+x]:localram[2368+x-1632])!==expected_code[x])$fatal(1,"frozen executable changed");
            // Source is actual cold projection in RAM. Native handoff must
            // consume and validate its private marker, not a testbench write.
            localram[3760]=1;localram[3761]=localram[3774];localram[143]=send_pc;
            prior_phase=localram[3765];localram[3740]=78;run;
            if(localram[3764]!==1||localram[3765]!==prior_phase||localram[3738]!==1||localram[3776]!==0)$fatal(1,"stale projection metadata adopted");
            localram[3740]=77;run;
            if(localram[3764]!==0||localram[3765]!==1||localram[3767]!==0||localram[3776]!==0||localram[3738]!==0)$fatal(1,"sender begin");
            localram[143]=thaw_pc;run;
            if(localram[3781]!==2||localram[3780]!==1)$fatal(1,"active thaw admitted");
            for(off=0;off<n+64+mem;off=off+256)begin
              num=(n+64+mem-off<256)?n+64+mem-off:256;
              localram[3760]=2;localram[143]=send_pc;run;
              if(localram[3764]!==0||localram[3776]!==num||localram[3767]!==off)$fatal(1,"sender ready");
              for(x=0;x<256;x++)begin
                if(x>=num)wordval=0;
                else if(off+x<n)wordval=expected_code[off+x];
                else wordval=expected_snapshot[off+x-n];
                if(localram[6012+x]!==wordval)$fatal(1,"sender actual word mismatch %d %d",off,x);
              end
              $fwrite(raw_stream,"%04h %04h",off,num);
              for(x=0;x<num;x++)$fwrite(raw_stream," %04h",localram[6012+x]);
              $fdisplay(raw_stream,"");
              localram[3760]=3;localram[3762]=off;localram[3763]=num;run;
              if(localram[3764]!==((off+num==n+64+mem)?3:0)||localram[3776]!==0||localram[3767]!==off+num)$fatal(1,"sender ack");
              for(x=0;x<256;x++)if(localram[6012+x]!==0)$fatal(1,"sender ack scrub");
            end
            localram[143]=thaw_pc;run;
            if(localram[3780]!==0||localram[3732]!==0||localram[3781]!==1||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"thaw result");
            for(x=5500;x<6012;x++)if(localram[x]!==0)$fatal(1,"thaw projection scrub");
            localram[143]=event_pc;
          end else if(SNAPSHOT_COLD && snapshot_capture==3)begin''')
    once('    $fclose(f);if(snapshot_dump)$fclose(snapshot_dump);','    $fclose(f);$fclose(raw_stream);if(snapshot_dump)$fclose(snapshot_dump);')
    if shared:
        once('addr==3781||(localram[3780]==1&&addr==2784)','addr==3781||(loading&&code_address(addr))||(localram[3780]==1&&addr==2784)')
        once('(addr>=3732&&addr<=3781)||code_address(addr)','(addr>=3732&&addr<=3785)||code_address(addr)')
        once('(addr==3781)||(snapshot_exec && ((addr>=3732&&addr<=3781)', '(addr==3781)||(loading&&addr==3782)||(snapshot_exec && ((addr>=3732&&addr<=3785)')
        once("localram[14760]=16'(mem);",'''localram[14760]=16'(mem);
              // The current header can impersonate another supported shape;
              // the load-time profile must not be replaced by that shape.
              localram[14756]=(mem==85)?1016:1018;localram[14760]=(mem==85)?66:85;run;
              if(localram[3781]!==0||localram[3780]!==0||reads!=frozen_reads||writes!=frozen_writes)$fatal(1,"alternate executable shape admitted");
              localram[14756]=expected_code[4];localram[14760]=expected_code[8];''')

        once('localram[143]=thaw_pc;run;\n            if(localram[3781]!==2',"""// Withdraw actual loaded shape during an active stream.
            localram[14760]=16'(mem+1);localram[3760]=2;run;
            if(localram[3764]!==4||localram[3765]!==3||localram[3776]!==0)$fatal(1,"midstream shape drift admitted");
            localram[14760]=16'(mem);run;
            if(localram[3764]!==4||localram[3776]!==0)$fatal(1,"revoked shape revived");
            localram[143]=thaw_pc;run;if(localram[3780]!==0)$fatal;
            localram[143]=snapshot_pc;run;
            if(localram[3738]!==1||localram[3780]!==1||localram[3781]!==1)$fatal(1,"fresh freeze rejected");
            localram[3760]=1;localram[3761]=localram[3774];localram[143]=send_pc;run;
            if(localram[3764]!==0||localram[3765]!==1||localram[3776]!==0)$fatal(1,"fresh begin rejected");
            frozen_writes=writes;frozen_reads=reads;
            localram[143]=thaw_pc;run;
            if(localram[3781]!==2""")
    return s

def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--dump',type=Path);p.add_argument('--stream-out',type=Path);p.add_argument('--shared',action='store_true');p.add_argument('--mutation',choices=('drop-load','drop-event','drop-thaw','drop-stale','drop-handoff','drop-shape','drop-profile-latch','drop-shape-runtime'));a=p.parse_args()
    if a.shared:
        from atlas_native_office_shared_sender import source
    else:
        from atlas_native_office_frozen_sender import source
    r,l=assembled();raw=expected_image(a.profile);n=BankNative(r,l,raw);app=AppMachine(raw,TEXT);events=[]
    def event(kind,mode,val,capture=0):
        c=n.event(kind,mode,val,1,app)+3;bank=n.m.ram[2806]
        state=tuple(n.m.banks[STATE_BANKS[bank]][:64+n.m.mem]);frame=n.m.banks[FRAME_BANKS[bank]][:3764]
        expected=[0]*512
        if capture==1:expected[70:len(state)]=state[70:]
        events.append(((kind,mode,val,1,n.m.ram[2805],bank,n.m.ram[20],0),state,frame,capture,expected,c))
    event(START,TEXT,0,1)
    for ch in ('E7\n' if a.profile=='sheet' else 'E4\nTR1\nE7\n'):
        app.key(ord(ch));event(KEY,TEXT,ord(ch),0)
    app.switch(GUI);event(MODE,GUI,0,1)
    # Genuine post-thaw event to verify state transition/return.
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),0)
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),3)
    body=source(a.mutation) if a.shared else source(a.profile,a.mutation)
    asm=['@143','A=M','0;JMP']+body.splitlines()+['(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);symbols=labels.copy();rom=[int(w,2) for w in second_pass(asm,symbols)];assert symbols==labels
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom.hex').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hexwords(words):return ' '.join(f'{w:04x}' for w in words)+'\n'
        with (t/'vectors').open('w') as f:
            f.write(f'1\n{len(raw)//2} {n.m.mem} {len(events)}\n'+hexwords(struct.unpack('<'+'H'*(len(raw)//2),raw)))
            for hdr,state,frame,capture,expected,c in events:
                f.write(' '.join(map(str,hdr))+'\n'+f'{capture} {c}\n'+hexwords(state)+hexwords(frame)+hexwords(expected))
        hw=ROOT/'Hardware';tb=t/'tb.sv';tb.write_text(modify_tb((hw/'tb_atx3_banked.sv').read_text(),a.mutation,a.shared))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv']
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_atx3_banked','-Ptb_atx3_banked.SNAPSHOT_TEST=1','-Ptb_atx3_banked.SNAPSHOT_COLD=1','-o',str(t/'tb'),*(str(hw/x) for x in files),str(tb)],check=True)
        q=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom.hex"}',f'+fixture={t/"vectors"}',*(f'+{arg}_pc={labels[name]}' for arg,name in [('return','RETURN'),('load','ATX3_LOAD'),('event','ATX3_EVENT'),('init','INIT_BANK'),('snapshot','OFFICE_FREEZE'),('snapshot_end','RETURN'),('send','OFFICE_SEND'),('thaw','OFFICE_THAW')]),f'+snapshot_dump={t/"dump"}',f'+stream={t/"stream"}'],capture_output=True,text=True,timeout=300)
        print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
        lines=(t/'stream').read_text().splitlines();wanted=[e for e in events if e[3]==1];assert len(lines)==9*len(wanted)
        code=struct.unpack('<'+'H'*(len(raw)//2),raw)
        for i,e in enumerate(wanted):
            actual=[]
            for line in lines[i*9:(i+1)*9]:
                off,num,*words=map(lambda x:int(x,16),line.split());assert off==len(actual) and num==len(words)
                actual.extend(words)
            expect=code+tuple(e[4][:64+n.m.mem]);assert tuple(actual)==expect
        if a.stream_out:
            with a.stream_out.open('xb') as out:out.write(struct.pack('<'+'H'*len(actual),*actual))
        if a.dump:
            with a.dump.open('xb') as out:out.write((t/'dump').read_bytes())
    print('PASS',a.profile,'shared' if a.shared else 'fixed',len(events),'ordinary events,',len(wanted),'actual frozen full streams; fixture routine ROM',labels['RETURN']-labels['OFFICE_FREEZE'],'words; full ROM SHA256',hashlib.sha256(struct.pack('<'+'H'*len(rom),*rom)).hexdigest())
if __name__=='__main__':main()

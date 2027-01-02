"""Actual linked test-only native office projection after real guest events."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,source as banked_source,first_pass,second_pass,assembled,STATE_BANKS,FRAME_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from test_atx3_banked import BankNative
from atlas_native_office_identity import expected_image,PROFILES
from atlas_native_office_projection import source
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db

def modify_tb(s):
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    once('module tb_atx3_banked #(parameter RENDER_TEST=0, SNAPSHOT_TEST=0, SNAPSHOT_COLD=0);',
         'module tb_atx3_banked #(parameter RENDER_TEST=0, SNAPSHOT_TEST=0, SNAPSHOT_COLD=0);')
    once('integer snapshot_pc,snapshot_end_pc,','integer projection_copy_pc,projection_flip_done; integer snapshot_pc,snapshot_end_pc,')
    once('while(pc!==ret && !fault && cycles<12000000) begin pulse;cycles=cycles+1;end',
         '''while(pc!==ret && !fault && cycles<12000000) begin
          if((snapshot_capture==5||snapshot_capture==7||snapshot_capture==8||snapshot_capture==9)&&!projection_flip_done&&pc==projection_copy_pc)begin
            case(snapshot_capture)
              5:localram[2368+n-1632-1]=localram[2368+n-1632-1]^16'h0001;
              7:begin localram[3610]=78;localram[3611]=78;localram[3527]=78;end
              8:localram[2806]=16'(1-bank);
              9:localram[3733]=localram[3733]+1;
              default:;
            endcase
            projection_flip_done=1;
          end
          pulse;cycles=cycles+1;end''')
    once('if(SNAPSHOT_COLD && snapshot_exec && (mw || banknum!=208+active || !window.write_protect))',
         'if(SNAPSHOT_COLD && snapshot_exec && (mw || banknum!=208+active || !window.write_protect || ma[11:0]<70 || ma[11:0]>=64+mem))')
    once('ma[11:0]==64);','ma[11:0]==70);')
    once('if(SNAPSHOT_COLD && $value$plusargs("snapshot_dump=%s",snapshot_dump_file))begin',
         'if(!$value$plusargs("projection_copy_pc=%d",projection_copy_pc))$fatal;\n    if(SNAPSHOT_COLD && $value$plusargs("snapshot_dump=%s",snapshot_dump_file))begin')
    once('total=0;event_count=0;inject=0;','total=0;event_count=0;inject=0;snapshot_capture=0;projection_flip_done=1;')
    once('localram[3735]=snapshot_capture;','localram[3735]=snapshot_capture;projection_flip_done=1;')
    once('if(SNAPSHOT_COLD && (snapshot_capture==1||snapshot_capture==3) && want==1)begin',
         'if(SNAPSHOT_COLD && snapshot_capture>=1 && want==1)begin')
    once('active=bank;localram[143]=snapshot_pc;\n            if(snapshot_capture==3)inject=2;\n            run;',
         '''active=bank;localram[143]=snapshot_pc;
            if(snapshot_capture==3)inject=2;
            if(snapshot_capture==4)localram[3611]=78;
            if(snapshot_capture==5||snapshot_capture==7||snapshot_capture==8||snapshot_capture==9)projection_flip_done=0;
            if(snapshot_capture==6)begin
              localram[3738]=1;localram[3739]=13;localram[3740]=99;
              for(l=5500;l<=6011;l=l+1)localram[l]=16'h1234;
            end
            run;
            if(snapshot_capture==5||snapshot_capture==7||snapshot_capture==8||snapshot_capture==9)begin
              if(!projection_flip_done)$fatal(1,"missing injected capture drift");
              if(snapshot_capture==5)localram[2368+n-1632-1]=localram[2368+n-1632-1]^16'h0001;
              if(snapshot_capture==8)localram[2806]=16'(bank);
            end''')
    once('localram[3739]!==external[bank*4096]','localram[3739]!==64+mem')
    once('end else if(SNAPSHOT_COLD && snapshot_capture==3)begin','end else if(SNAPSHOT_COLD && (snapshot_capture==3||snapshot_capture==4||snapshot_capture==5||snapshot_capture==7||snapshot_capture==8||snapshot_capture==9))begin')
    once('''          end else begin
            if(localram[3738]!==0)$fatal(1,"snapshot published on failed or unrequested event");''','''          end else if(snapshot_capture==6)begin
            if(localram[3738]!==1||localram[3739]!==13||localram[3740]!==99||localram[3752]!==2)$fatal(1,"busy snapshot metadata changed");
            for(l=5500;l<=6011;l=l+1)if(localram[l]!==16'h1234)$fatal(1,"busy snapshot payload touched");
          end else begin
            if(localram[3738]!==0)$fatal(1,"snapshot published on failed or unrequested event");''')
    return s

def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--iverilog-root',type=Path,required=True)
    p.add_argument('--mutation',choices=('drop-wp','skip-post-proof','copy-scratch','skip-restore','drop-owner-recheck','drop-bank-recheck','drop-version-recheck'));p.add_argument('--dump',type=Path);a=p.parse_args()
    r,l=assembled();raw=expected_image(a.profile);n=BankNative(r,l,raw);app=AppMachine(raw,TEXT);events=[]
    decoder,encoder=(sheet.snapshot,sheet.encode_sheet) if a.profile=='sheet' else (db.snapshot,db.encode_db)
    def event(kind,mode,val,capture=0):
        c=n.event(kind,mode,val,1,app)+3;bank=n.m.ram[2806]
        state=tuple(n.m.banks[STATE_BANKS[bank]][:64+n.m.mem]);frame=n.m.banks[FRAME_BANKS[bank]][:3764]
        expected=[0]*512
        if capture==1:
            expected[70:len(state)]=state[70:]
            assert encoder(decoder(raw,tuple(expected[:len(state)])))==encoder(decoder(raw,state))
        if capture==6:expected=[0x1234]*512
        events.append(((kind,mode,val,1,n.m.ram[2805],bank,n.m.ram[20],0),state,frame,capture,expected,c))
    event(START,TEXT,0,1)
    for ch in ('E7\n' if a.profile=='sheet' else 'E4\nTR1\nE7\n'):
        app.key(ord(ch));event(KEY,TEXT,ord(ch),1 if ch=='\n' else 0)
    app.switch(GUI);event(MODE,GUI,0,1)
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),4)
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),5)
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),6)
    for drift in (7,8,9):
        app.key(ord('Q'));event(KEY,GUI,ord('Q'),drift)
    app.key(ord('Q'));event(KEY,GUI,ord('Q'),3)
    body=source(a.profile,a.mutation)
    asm=['@143','A=M','0;JMP']+banked_source().splitlines()+['(INIT_BANK)','@17767','D=A','@BANK_CTRL','M=D','@RETURN','0;JMP']+body.splitlines()+['(DONE)','@RETURN','0;JMP','(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);symbols=labels.copy();rom=[int(w,2) for w in second_pass(asm,symbols)];assert symbols==labels
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom.hex').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hexwords(words):return ' '.join(f'{w:04x}' for w in words)+'\n'
        with (t/'vectors').open('w') as f:
            f.write(f'1\n{len(raw)//2} {n.m.mem} {len(events)}\n'+hexwords(struct.unpack('<'+'H'*(len(raw)//2),raw)))
            for hdr,state,frame,capture,expected,c in events:
                f.write(' '.join(map(str,hdr))+'\n'+f'{capture} {c}\n'+hexwords(state)+hexwords(frame)+hexwords(expected))
        hw=ROOT/'Hardware';tb=t/'tb.sv';tb.write_text(modify_tb((hw/'tb_atx3_banked.sv').read_text()))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv']
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_atx3_banked','-Ptb_atx3_banked.SNAPSHOT_TEST=1','-Ptb_atx3_banked.SNAPSHOT_COLD=1','-o',str(t/'tb'),*(str(hw/x) for x in files),str(tb)],check=True)
        q=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom.hex"}',f'+fixture={t/"vectors"}',*(f'+{arg}_pc={labels[name]}' for arg,name in [('return','RETURN'),('load','ATX3_LOAD'),('event','ATX3_EVENT'),('init','INIT_BANK'),('snapshot','OFFICE_CAPTURE'),('snapshot_end','DONE'),('projection_copy','OFFICE_COPY')]),f'+snapshot_dump={t/"dump"}'],capture_output=True,text=True,timeout=300)
        print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
        lines=(t/'dump').read_text().splitlines();wanted=[e for e in events if e[3]==1]
        assert len(lines)==2*len(wanted)
        for idx,event_data in enumerate(wanted):
            meta=[int(v,16) for v in lines[2*idx].split()]
            projected=tuple(int(v,16) for v in lines[2*idx+1].split())
            assert projected==tuple(event_data[4]) and meta[2]==64+n.m.mem and meta[3]==77
            assert encoder(decoder(raw,projected[:meta[2]]))==encoder(decoder(raw,tuple(event_data[1])))
        if a.dump:
            with a.dump.open('xb') as final:final.write((t/'dump').read_bytes())
    print('PASS',a.profile,'actual native events',len(events),'projection captures/faults, isolated ROM',len(rom),'words')
if __name__=='__main__':main()

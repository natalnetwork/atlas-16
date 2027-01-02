"""Actual CPU/bridge import fixture from typed C state into inactive pair.
Reference AppMachine and independent original banked event checks.
No production file receipt/transport or guest RAM authority.
"""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass,assembled,STATE_BANKS,FRAME_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from test_atx3_banked import BankNative
from atlas_native_office_identity import expected_image,PROFILES

def modify_tb(s):
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    once('integer load_pc,event_pc,init_pc,ret,','integer import_pc,restore,status,old_reads,old_writes,expected_retire,\n    load_pc,event_pc,init_pc,ret,')
    once('logic rendering=0,pixel_clk=0,pixel_rst=1;','logic rendering=0,pixel_clk=0,pixel_rst=1,import_exec=0;')
    once('if(!mw && (banknum==(208+active) || banknum==(210+active)) && !window.write_protect)', 'if(import_exec&&!mw&&banknum==208+active)$fatal(1,"import read old published state");\n        if(!mw && (banknum==(208+active) || banknum==(210+active)) && !window.write_protect)')
    once('(SNAPSHOT_TEST && addr==3735) ||','(import_exec && ((addr>=5500&&addr<5564+mem)||(addr>=3786&&addr<=3791))) || addr==3786 ||')
    once('if(!((snapshot_exec && ((addr>=3738&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=5500&&addr<=6011)))','if(!((import_exec && ((addr>=5500&&addr<5564+mem)||(addr>=3786&&addr<=3791)||(addr>=2800&&addr<=2803))) || (snapshot_exec && ((addr>=3738&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=5500&&addr<=6011)))')
    once('!$value$plusargs("event_pc=%d",event_pc)||!$value$plusargs("init_pc=%d",init_pc))','!$value$plusargs("event_pc=%d",event_pc)||!$value$plusargs("init_pc=%d",init_pc)||!$value$plusargs("import_pc=%d",import_pc))')
    once('loading=0;localram[2805]=0;localram[2806]=0;localram[143]=event_pc;','loading=0;localram[2805]=0;localram[2806]=0;localram[143]=event_pc;localram[3786]=0;localram[3788]=0;')
    once('localram[20]=marker;localram[2800]=ret;localram[2801]=kind;localram[2802]=mode;localram[2803]=val;', '''localram[20]=marker;localram[2800]=ret;localram[2801]=kind;localram[2802]=mode;localram[2803]=val;
        if($fscanf(f,"%d %d %d",restore,status,expected_retire)!=3)$fatal(1,"missing import fixture");
        import_exec=(restore!=0);
        if(import_exec)begin
          localram[143]=import_pc;localram[3786]=1;localram[3787]=64+mem;
          for(l=0;l<64+mem;l=l+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"candidate word");localram[5500+l]=wordval;end
          if(restore==2)localram[3787]=64+mem+1;
          if(restore==3)localram[5500]=16'h1234;
          old_reads=reads;old_writes=writes;
        end''')
    once('active=localram[2806];event_retires_before=retired;run;', '''active=localram[2806];event_retires_before=retired;run;
        if(!import_exec && !inject && retired-event_retires_before!=expected_retire)$fatal(1,"ordinary event cycle regression got=%d want=%d",retired-event_retires_before,expected_retire);
        if(import_exec)begin
          if(inject)begin
            if(localram[3788]!==0||localram[3786]!==2)$fatal(1,"failed restore published ready");
          end else begin
            if(localram[3788]!==status||localram[3786]!==0)$fatal(1,"restore result %d %d",localram[3788],status);
            for(l=0;l<64+mem;l=l+1)if(localram[5500+l]!==0)$fatal(1,"candidate not scrubbed");
            if(status==2&&(reads!=old_reads||writes!=old_writes))$fatal(1,"rejected restore touched external state");
          end
          import_exec=0;localram[143]=event_pc;
        end''')
    return s

def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutation',choices=('drop-length','drop-scratch','drop-restore-branch'));a=p.parse_args()
    from atlas_native_office_restore import source
    raw=expected_image(a.profile);candidate=a.state.read_bytes()
    poolwords=64+struct.unpack_from('<H',raw,16)[0]
    assert len(candidate)==poolwords*2
    words=struct.unpack('<'+'H'*poolwords,candidate);assert words[:70]==(0,)*70
    r,l=assembled();n=BankNative(r,l,raw);app=AppMachine(raw,TEXT);events=[]
    def record(kind,mode,val,want,restore=0,status=0,inject=0,cycles=0):
        bank=n.m.ram[2806]
        state=tuple(n.m.banks[STATE_BANKS[bank]][:poolwords]);frame=tuple(n.m.banks[FRAME_BANKS[bank]][:3764])
        events.append(((kind,mode,val,want,n.m.ram[2805],bank,n.m.ram[20],inject),restore,status,cycles,state,frame))
    def ordinary(kind,mode,val):
        c=n.event(kind,mode,val,1,app);record(kind,mode,val,1,cycles=c+3+(6 if kind==MODE else 0))
    def restore(mode):
        # Independent oracle: load canonical model state into reference
        # AppMachine and force original native MODE to redraw via opposite mode.
        app._locals=words[:64];app._memory=words[64:];app._dispatch(mode,MODE,0)
        active=n.m.ram[2806];n.m.banks[STATE_BANKS[active]][:poolwords]=words
        n.m.ram[2805]=GUI if mode==TEXT else TEXT
        n.event(MODE,mode,0,1,app);record(MODE,mode,0,1,1,1)
        from atlas_sheet_exchange import snapshot as sheet_snapshot
        from atlas_db_exchange import snapshot as db_snapshot
        snap=sheet_snapshot if a.profile=='sheet' else db_snapshot
        assert snap(raw,app._locals+app.memory)==snap(raw,words)
    ordinary(START,TEXT,0)
    record(MODE,TEXT,0,1,2,2)  # invalid length, old state/frame retained
    record(MODE,TEXT,0,1,3,2)  # nonzero scratch, rejected
    restore(TEXT)
    app.key(ord('N'));ordinary(KEY,TEXT,ord('N'))
    app.switch(GUI);ordinary(MODE,GUI,0)
    restore(GUI)
    app.key(ord('Q'));ordinary(KEY,GUI,ord('Q'))
    record(MODE,GUI,0,0,1,0,1) # actual inactive-state write bus fault
    body=source(a.profile,a.mutation)
    asm=['@143','A=M','0;JMP']+body.splitlines()+['(INIT_BANK)','@17767','D=A','@BANK_CTRL','M=D','@RETURN','0;JMP','(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(w,2) for w in second_pass(asm,sym)];assert sym==labels
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom.hex').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hw(w):return ' '.join(f'{v:04x}' for v in w)+'\n'
        with (t/'vectors').open('w') as f:
            f.write(f'1\n{len(raw)//2} {poolwords-64} {len(events)}\n'+hw(struct.unpack('<'+'H'*(len(raw)//2),raw)))
            for hdr,restore_flag,status,cycles,state,frame in events:
                f.write(' '.join(map(str,hdr))+'\n'+f'{restore_flag} {status} {cycles}\n')
                if restore_flag:f.write(hw(words))
                f.write(hw(state)+hw(frame))
        h=ROOT/'Hardware';tb=t/'tb.sv';tb.write_text(modify_tb((h/'tb_atx3_banked.sv').read_text()))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv']
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_atx3_banked','-o',str(t/'tb'),*(str(h/x) for x in files),str(tb)],check=True)
        q=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom.hex"}',f'+fixture={t/"vectors"}',*(f'+{arg}_pc={labels[name]}' for arg,name in [('return','RETURN'),('load','ATX3_LOAD'),('event','ATX3_EVENT'),('init','INIT_BANK'),('import','OFFICE_IMPORT')])],capture_output=True,text=True,timeout=300)
        print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print('PASS',a.profile,len(events),'events; two same-mode live candidate restorations, two refusals, one write fault; import ROM words',labels['INIT_BANK']-labels['OFFICE_IMPORT'])
if __name__=='__main__':main()

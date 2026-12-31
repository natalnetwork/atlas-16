"""Link the real banked event executor and isolated snapshot at the YIELD edge.
Test-only fixture supplies trusted freeze/owner/version; no active ROM change.
"""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,source,first_pass,second_pass,assembled,STATE_BANKS,FRAME_BANKS
from test_atx3_banked import BankNative
from atlas_edit_app import editor_image
from atlas_app import AppMachine,TEXT,GUI,START,KEY,ACTION,MODE


def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--negative',action='store_true');p.add_argument('--cold',action='store_true');p.add_argument('--dump',type=Path);p.add_argument('--mutation',choices=('drop-wp','drop-restore'));a=p.parse_args()
    r,l=assembled();raw=editor_image(writer=True);n=BankNative(r,l,raw);app=AppMachine(raw,TEXT);events=[]
    def event(kind,mode,val,want=1,capture=1,inject=0):
        if inject:
            # Third inactive-bank write fail-stop retains the old published state.
            bank=n.m.ram[2806];event_retires=0
        else:
            event_retires=n.event(kind,mode,val,want,app if want==1 else None)+3;bank=n.m.ram[2806]
        state=n.m.banks[STATE_BANKS[bank]][:64+n.m.mem];frame=n.m.banks[FRAME_BANKS[bank]][:3764]
        expected=[0]*512
        if capture==1 and want==1:
            chars=[ord(c) for c in app.frame.view.text]
            for i,c in enumerate(chars):expected[i//2]|=c<<(8*(i%2))
        events.append(((kind,mode,val,want,n.m.ram[2805],bank,n.m.ram[20],inject),state,frame,capture,expected,event_retires))
    event(START,TEXT,0,capture=1)
    for char in 'Atlas16\n':
        app.key(ord(char));event(KEY,TEXT,ord(char),capture=int(char in '6\n'))
    app.key(256);event(KEY,TEXT,256,capture=1)
    app.key(8);event(KEY,TEXT,8,capture=1)
    app.switch(GUI);event(MODE,GUI,0,capture=1)
    app.action(2);event(ACTION,GUI,2,capture=1)
    for char in 'Writer!':
        app.key(ord(char));event(KEY,GUI,ord(char),capture=(2 if char=='i' else int(char in 'r!')))
    # Invalid profile and a simulated delayed backing RAM write failure.
    n.m.ram[20]=1;event(MODE,TEXT,0,want=2,capture=1);n.m.ram[20]=2
    if a.cold:
        app.key(65);event(KEY,GUI,65,capture=3)
    else:event(KEY,GUI,65,want=0,capture=1,inject=1)
    core=source();old='@2804\nM=1\n@A3B_RETURN_RAW\n0;JMP\n';assert core.count(old)==1
    if not a.negative and not a.cold:
        core=core.replace(old,'@2804\nM=1\n@3735\nD=M-1\n@A3B_RETURN_RAW\nD;JNE\n@DOC_SNAPSHOT\n0;JMP\n')
    snapshot=(ROOT/'Software/os/native_document_snapshot_candidate.asm').read_text()
    if a.cold and not a.negative:
        # The candidate is generated only for this test; the predecessor
        # serializer itself stays unchanged.
        from atlas_native_document_cold import source as cold_source
        snapshot=cold_source(snapshot)
        if a.mutation=='drop-wp':
            target='@16384\nD=D+A\n';assert snapshot.count(target)==1;snapshot=snapshot.replace(target,'',1)
        if a.mutation=='drop-restore':
            target='@3753\nD=M\n@BANK_CTRL\nM=D\nD=M\n@3753\nD=D-M\n@DOC_BAD\nD;JNE\n';assert snapshot.count(target)==1;snapshot=snapshot.replace(target,'',1)
    src=['@143','A=M','0;JMP']+core.splitlines()+['(INIT_BANK)','@17767','D=A','@BANK_CTRL','M=D','@RETURN','0;JMP']+snapshot.splitlines()+['(DONE)',*( ['@RETURN','0;JMP'] if a.cold else ['@A3B_RETURN_RAW','0;JMP'] ),'(RETURN)','@RETURN','0;JMP']
    labels=first_pass(src);symbols=labels.copy();rom=[int(w,2) for w in second_pass(src,symbols)];assert labels==symbols
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom.hex').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def words(data):return ' '.join(f'{w:04x}' for w in data)+'\n'
        with (t/'vectors').open('w') as f:
            f.write(f'1\n{len(raw)//2} {n.m.mem} {len(events)}\n'+words(struct.unpack(f'<{len(raw)//2}H',raw)))
            for hdr,state,frame,capture,expected,event_retires in events:
                f.write(' '.join(map(str,hdr))+'\n'+f'{capture} {event_retires}\n'+words(state)+words(frame)+words(expected))
        hw=ROOT/'Hardware';top='tb_atx3_banked';files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atx3_banked.sv','experimental/atlas_720_text_mode.sv','experimental/atlas_854_text_mmio.sv','experimental/atlas_720_cell_coords.sv']
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
        cmd=[str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s',top,'-P'+top+'.SNAPSHOT_TEST=1','-P'+top+'.SNAPSHOT_COLD='+str(int(a.cold)),'-o',str(t/'tb'),*(str(hw/file) for file in files)]
        subprocess.run(cmd,check=True,timeout=120)
        args=[str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom.hex"}',f'+fixture={t/"vectors"}',*(f'+{arg}_pc={labels[label]}' for arg,label in [('return','RETURN'),('load','ATX3_LOAD'),('event','ATX3_EVENT'),('init','INIT_BANK'),('snapshot','DOC_SNAPSHOT'),('snapshot_end','DONE')])]
        if a.dump:
            assert a.cold and not a.negative and not a.mutation;args.append(f'+snapshot_dump={a.dump.resolve()}')
        q=subprocess.run(args,text=True,capture_output=True,timeout=180);print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print(f'PASS {len(events)} linked real native Writer events; isolated test-only save boundary')
if __name__=='__main__':main()

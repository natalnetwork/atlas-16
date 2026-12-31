"""Actual Hack CPU RTL accepts only complete canonical frozen document images.
Standalone assembler slice with fixture-only protected version/owner controls.
"""
import argparse,random,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass
SRC=ROOT/'Software/os/native_document_snapshot_candidate.asm'

def cases():
    r=random.Random(1629)
    values=[10,*range(32,127)]
    for n in (0,1,2,3,7,255,256,257,511,512,513,1023,1024):
        data=[r.choice(values) for _ in range(n)]
        for bank in (0,1): yield n,n//2,bank,0,data,1
    for n,caret in ((1025,0),(65535,0),(1,2),(2,65535)):
        yield n,caret,0,0,[65]*min(n,1024),0
    for bad in (0,9,13,31,127,255,256,32768,65535):
        for pos in (0,1,512,1023):
            data=[65]*1024;data[pos]=bad;yield 1024,512,0,0,data,0
    for fault in range(1,16): yield 513,256,1,fault,[65,10,90]*171,0
    yield 513,256,1,16,[65,10,90]*171,0

def main():
    p=argparse.ArgumentParser();p.add_argument('--verilator',required=True,type=Path);p.add_argument('--mutation',choices=('drop-version','drop-owner','bad-padding','drop-busy','drop-bank'));a=p.parse_args()
    source=SRC.read_text()
    if a.mutation:
        old,new={
            'drop-busy':('@3738\nD=M\n@DOC_BUSY\nD;JNE\n',''),
            'drop-bank':('@2806\nD=M\n@3744\nD=D-M\n@DOC_BAD\nD;JNE\n',''),
            'drop-version':('@3733\nD=M\n@3741\nD=D-M\n@DOC_BAD\nD;JNE\n',''),
            'drop-owner':('@3610\nD=M\n@3740\nD=D-M\n@DOC_BAD\nD;JNE\n',''),
            'bad-padding':('(DOC_ODD)\n@3749\nM=0\n','(DOC_ODD)\n@3749\nM=1\n'),
        }[a.mutation];assert source.count(old)==1,(a.mutation,source.count(old));source=source.replace(old,new,1)
    asm=['@DOC_SNAPSHOT','0;JMP','(DONE)','@DONE','0;JMP']+source.splitlines();labels=first_pass(asm);sym=labels.copy();rom=[int(w,2) for w in second_pass(asm,sym)];assert sym==labels,(set(sym)-set(labels))
    data=[(*row,1) for row in cases()]
    # Real reference ATX3 Writer app edits, not a reconstruction of its
    # bytecode or requested frame; snapshot receives its own committed heap.
    from atlas_edit_app import editor_image
    from atlas_app import AppMachine,TEXT,GUI
    app=AppMachine(editor_image(writer=True,seeded=True),TEXT,editor_services=True,editor_open=True,seed="Dear Reader,\n")
    app.key(259)
    for char in "Atlas16 saves." : app.key(ord(char))
    for mode in (TEXT,GUI):
        app.switch(mode);app.key(8);app.key(ord('!'))
        n,caret=app._locals[:2];chars=list(app.memory[:n])
        assert bytes(chars).decode('ascii')==app.frame.view.text and caret==app.frame.view.caret
        data.append((n,caret,mode-1,0,chars,1,mode))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom.hex').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        with (t/'cases').open('w') as f:
            f.write(f'{len(data)}\n')
            for n,caret,bank,fault,chars,ok,mode in data:
                packed=[(chars[i]|((chars[i+1] if i+1<n else 0)<<8)) for i in range(0,n,2)] if ok else []
                packed +=[0]*(512-len(packed))
                if fault==16:packed=[0x1234]*512
                f.write(f'{n} {caret} {bank} {fault} {len(chars)} {ok} {mode}\n'+' '.join(f'{x:04x}' for x in chars)+'\n'+' '.join(f'{x:04x}' for x in packed)+'\n')
        hw=ROOT/'Hardware';top='tb_native_document_snapshot';cmd=[str(a.verilator.resolve()),'--binary','--timing','-Wno-fatal','--top-module',top,'--Mdir',str(t/'obj'),'-j','4',str(hw/'hack_cpu.sv'),str(hw/(top+'.sv'))]
        with (t/'build.log').open('w') as log:
            q=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        if q.returncode:raise RuntimeError((t/'build.log').read_text()[-8000:])
        run=subprocess.run([str(t/'obj'/('V'+top)),f'+rom={t/"rom.hex"}',f'+fixture={t/"cases"}',f'+done={labels["DONE"]}',f'+copy={labels["DOC_COPY"]}'],capture_output=True,text=True,timeout=120)
        print(run.stdout,run.stderr,sep='\n');assert run.returncode==0
    print(f'PASS {len(data)} exact native snapshot cases, {len(rom)} assembled ROM words; isolated source capture only')
if __name__=='__main__':main()

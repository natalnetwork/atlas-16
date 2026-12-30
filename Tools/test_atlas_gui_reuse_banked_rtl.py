"""Real current overlay store, CPU, protected window and common timer ISR."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_gui_reuse_banked import build,ROOT
from test_atlas_gui_frame_compare_rtl import read_trace

def main(font,tool,*,cursor_overlay=False):
    builder=build
    if cursor_overlay:
        from atlas_cursor_overlay import build as builder
    raw,_,l,_,_=builder(profile_source(font,True))
    a=[0]*4096;a[:4]=[1,3,0,2];a[4:12]=[36,12,8,0,0,0,0,3];a[260:263]=[65,66,67]
    diff=a.copy();diff[261]=68
    view=a.copy();view[2]=1
    cases=[]
    for sel in range(4):
        for kind in range(3):
            cases.append((kind,sel,0,1 if kind==2 else 0,1 if kind==0 else 2 if kind==1 else 0,a,a,2 if sel!=3 else 1))
        cases.append((2,sel,0,0,0,a,diff,1))
        cases.append((2,sel,0,0,0,view,view,1))
        for mode in (1,2,3,5):cases.append((2,sel,mode,0,0,a,a,1 if mode==1 or mode==3 else 0))
    cases.append((2,0,4,0,0,a,a,0))
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for kind,sel,mode,status,state,x,y,irq in cases:
                tr=read_trace(x,y) if kind==2 and mode in (0,3,4) else []
                if x[2]==1:tr=tr[:11]
                if mode==4:tr=tr[:1]
                f.write(f'{kind} {sel} {mode} {status} {state} {len(tr)} {irq}\n')
                f.write(' '.join(f'{v:04x}' for v in x+y)+'\n'+' '.join(f'{v:07x}' for v in tr)+'\n')
        files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_gui_reuse_banked.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_gui_reuse_banked','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        args={'arm':'GFX_REUSE_CALL_ARM','begin':'GFX_REUSE_CALL_BEGIN','try':'GFX_REUSE_CALL_TRY','ar':'REUSE_AFTER_ARM','br':'REUSE_AFTER_BEGIN','tr':'REUSE_AFTER_TRY','timer':'TIMER_ISR','trap':'GFX_REUSE_ROM_TRAP','fail':'FAIL'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{k}={l[v][1]}' for k,v in args.items()],check=True,timeout=240)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument("--cursor-overlay",action="store_true");a=p.parse_args();main(a.font,a.iverilog_root.resolve(),cursor_overlay=a.cursor_overlay)

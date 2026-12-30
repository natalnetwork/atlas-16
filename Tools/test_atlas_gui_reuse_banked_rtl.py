"""Real current overlay store, CPU, protected window and common timer ISR."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_gui_reuse_banked import build,ROOT
from test_atlas_gui_frame_compare_rtl import read_trace

def main(font,tool,*,cursor_overlay=False,writer_reuse=False,writer_fixture=None,report_path=None,owner_profile=False,cleanup_profile=False):
    builder=build
    if cursor_overlay:
        from atlas_cursor_overlay import build as builder
    if writer_reuse:
        from atlas_writer_reuse import build as builder
    if owner_profile:
        from atlas_dos_owner import build as builder
        writer_reuse=True
    if cleanup_profile:
        from atlas_dos_revoke_compact import build as builder
        writer_reuse=True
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
    if writer_reuse:
        w=[0]*4096;w[:4]=[2,5,1,2]
        w[4:12]=[36,12,8,0,0,0,0,3]
        w[12:20]=[37,31,62,792,382,1,3,2]
        w[260:265]=[65,66,67,68,69]
        wdiff=w.copy();wdiff[264]=70
        badview=w.copy();badview[2]=2
        # Exact Writer, same frame, accepted plain view, timer return.
        cases.extend([(0,0,17,0,1,w,w,2),(1,0,6,0,2,w,w,2),(2,0,6,1,0,w,w,2),
                      (2,0,13,0,0,w,wdiff,2),(2,0,14,0,0,w,w,2),
                      (2,0,12,0,0,a,a,2),(2,0,16,0,0,badview,badview,2)])
        for mode in (7,8,9,10,11,15,18,19,20):
            cases.append((2,1 if mode==10 else 0,mode,0,0,w,w,0 if mode==18 else 1))
        if writer_fixture:
            frames=json.loads(writer_fixture.read_text())['frames']
            real=[]
            for name in ('empty','seeded'):
                f=frames[name]
                assert f[2:4]==[1,2] and 0<f[0]<=32 and len(f)==260+f[1]
                views=[4+8*i for i in range(f[0]) if f[4+8*i]==37]
                assert len(views)==1 and all(type(x)==int and 0<=x<=65535 for x in f)
                real.append((f+[0]*(4096-len(f)),views[0]))
            for i,(frame,view_index) in enumerate(real):
                cases.append((2,0,21+i,1,0,frame,frame,2))
                diff=frame.copy();diff[view_index+5]^=1
                cases.append((2,0,23+i,0,0,frame,diff,2))

    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for kind,sel,mode,status,state,x,y,irq in cases:
                tr=read_trace(x,y) if kind==2 and mode in (0,3,4,6,12,13,14,16,21,22,23,24) else []
                if (x[2]==1 and mode in (0,3,4)) or mode==12:tr=tr[:11]
                if mode==4:tr=tr[:1]
                f.write(f'{kind} {sel} {mode} {status} {state} {len(tr)} {irq}\n')
                f.write(' '.join(f'{v:04x}' for v in x+y)+'\n'+' '.join(f'{v:07x}' for v in tr)+'\n')
        files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_gui_reuse_banked.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_gui_reuse_banked','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        args={'arm':'GFX_REUSE_CALL_ARM','begin':'GFX_REUSE_CALL_BEGIN','try':'GFX_REUSE_CALL_TRY','ar':'REUSE_AFTER_ARM','br':'REUSE_AFTER_BEGIN','tr':'REUSE_AFTER_TRY','timer':'TIMER_ISR','trap':'GFX_REUSE_ROM_TRAP','fail':'FAIL'}
        run=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{k}={l[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(run.stdout,end='');print(run.stderr,end='');run.check_returncode()
        if report_path:
            fields=('case','kind','selector','mode','clocks','retires','bank_stall_clocks','cpu_read_intents','cpu_write_intents','protected_ddr_reads','instruction_selector_writes','irq_returns','outcome')
            rows=[dict(zip(fields,map(int,line.split()[1:]))) for line in run.stdout.splitlines() if line.startswith('WRITER_GATE ')]
            assert len(rows)==len([case for case in cases if case[2]>=6])
            meaning={6:'plain Writer valid',7:'renderer identity mismatch',8:'syntax active',9:'font menu pending',10:'nonzero source page',11:'font bank changed',12:'Writer view absent',13:'changed payload',14:'renderer identity withdrawn during read',15:'generic mode with Writer receipt',16:'invalid view flag',17:'arm binds Writer identity',18:'unsafe IRQ',19:'font line height changed',20:'Editor with Writer receipt',21:'actual empty Writer frame',22:'actual seeded Writer frame',23:'actual empty Writer caret changed',24:'actual seeded Writer caret changed'}
            for row in rows:
                _,_,_,status,state,x,y,_=cases[row['case']]
                row.update(operation=('arm','begin','try')[row['kind']],scenario=meaning[row['mode']],expected_outcome=status,expected_receipt_state=state,
                           frame_a_sha256=hashlib.sha256(struct.pack('<4096H',*x)).hexdigest(),frame_b_sha256=hashlib.sha256(struct.pack('<4096H',*y)).hexdigest())
            report_path.write_text(json.dumps(dict(schema='atlas-writer-guard-rtl-v1',measurement='actual synchronous logical RTL guard only, fixed DDR fixture, not whole renderer or board',rows=rows),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument("--cursor-overlay",action="store_true");p.add_argument("--writer-reuse",action="store_true");p.add_argument("--writer-fixture",type=Path);p.add_argument("--report",type=Path);p.add_argument("--owner-profile",action="store_true");p.add_argument("--cleanup-profile",action="store_true");a=p.parse_args();main(a.font,a.iverilog_root.resolve(),cursor_overlay=a.cursor_overlay,writer_reuse=a.writer_reuse,writer_fixture=a.writer_fixture,report_path=a.report,owner_profile=a.owner_profile,cleanup_profile=a.cleanup_profile)

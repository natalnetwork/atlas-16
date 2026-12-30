"""Measure identical cursor initialization on actual synchronous RTL."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_gui_reuse_banked import build as old,ROOT
from atlas_cursor_overlay import build as new
from atlas_desktop_cursor_asm import cursor_words

def main(font,tool,report=None):
    src=profile_source(font,True)
    cases=[(sel,cap,fail,irq,ret,0) for sel in range(4)
           for cap,fail,irq in ((0xc016,-1,0),(0xc016,-1,1),(0xc016,0,0),(0xc016,63,1),(0xc016,127,1),(0, -1,0),(0xc015,-1,0))
           for ret in range(2)]
    cases += [(0,0xc016,-1,0,0,k) for k in (1,2,3)]
    cases += [(sel,0xc016,-1,0,ret,k) for sel in range(4) for ret in range(2) for k in (4,5,6)]
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        (d/'tile').write_text(''.join(f'{v:04x}\n' for v in cursor_words()))
        (d/'cases').write_text(str(len(cases))+'\n'+''.join(f'{s} {c:04x} {f} {i} {r} {k}\n' for s,c,f,i,r,k in cases))
        files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_cursor_overlay.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_cursor_overlay','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        profiles=[]
        for i,builder in enumerate((old,new)):
            raw,_,l,_,_=builder(src);(d/'rom').write_text(''.join(f'{v:04x}\n' for v in struct.unpack(f'<{len(raw)//2}H',raw)))
            args={'entry':'GFX_CURSOR_INIT','update':'GFX_CURSOR_UPDATE','desktop':'DESKTOP_CURSOR_ENTRY_READY','app':'APP_CURSOR_READY','timer':'TIMER_ISR','trap':'CURSOR_OVERLAY_TRAP' if i else 'FAIL','fail':'FAIL'}
            run=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"cases"}',f'+tile={d/"tile"}',f'+candidate={i}']+[f'+{k}={l[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
            print(run.stdout,end='');print(run.stderr,end='');run.check_returncode()
            vals=[x.split()[1:] for x in run.stdout.splitlines() if x.startswith('PERF ')]
            profiles.append([tuple(int(v,16 if j==8 else 10) for j,v in enumerate(row)) for row in vals])
        a,b=profiles;assert len(a)==len(b)==80
        for x,y in zip(a,b):
            assert x[0]==y[0] and x[4:6]==y[4:6] and x[7:9]==y[7:9]
            assert x[6]==0 and y[6]==(2 if cases[x[0]][1]==0xc016 and cases[x[0]][5]==0 else 0) and x[3]==y[3]
            if cases[x[0]][5]>=4:assert x==y,("hot update changed cycle profile",x,y)
        print('PERF baseline/candidate identical 56 cold plus 24 hot cases: clocks, retires, stalls, DDR reads/writes, selectors, IRQs, D')
        for idx in (0,2,4,6,8,10,12):
            print(cases[idx],a[idx][1:],b[idx][1:])
        for idx in (56,57,58): print(cases[a[idx][0]],a[idx][1:],b[idx][1:])
        if report is not None:
            fields=('case','clocks','retires','bank_stall_clocks','ddr_reads','ddr_writes','instruction_selector_writes','irq_returns','D','cpu_read_intents','cpu_write_intents')
            rows=[]
            for x,y in zip(a,b):
                sel,cap,fail_offset,irq,ret,kind=cases[x[0]]
                rows.append(dict(input=dict(selector=sel,capability=cap,readback_error_index=fail_offset,timer_irq=irq,continuation=ret,kind={0:'init',4:'move',5:'unchanged',6:'hide'}[kind]),baseline=dict(zip(fields,x)),candidate=dict(zip(fields,y))))
            result=dict(schema='atlas-rom-cycles-v1',measurement='actual synchronous logical RTL; fixed DDR fixture delay; not FPGA timing',rows=rows)
            report.write_text(json.dumps(result,indent=2)+'\n')
        print('PASS paired actual RTL cycle profiles')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument("--report",type=Path);a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.report)

"""Measure identical DOS cleanup on actual synchronous logical RTL."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_owner import build as old
from atlas_dos_revoke_compact import build as new
from test_atlas_dos_cleanup import cases,seeds,expected,entry_stop
from atlas_instruction_image import sha
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('case','clocks','retires','bank_stall_clocks','cpu_read_intents','cpu_write_intents','local_writes','instruction_selector_writes','bank_selector_writes','irq_returns')
def main(font,tool,report):
    src=profile_source(font,True);rows=cases()
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    profiles=[];hashes=[];reports=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_cleanup.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_cleanup','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        for builder in (old,new):
            raw,_,l,r,_=builder(src);hashes.append(sha(raw));reports.append(r)
            (d/'rom').write_text(''.join(f'{v:04x}\n' for v in struct.unpack(f'<{len(raw)//2}H',raw)))
            with (d/'cases').open('w') as f:
                f.write(f'{len(rows)}\n')
                for sel,hook,mode,irq in rows:
                    init=seeds(sel,hook,mode);end=expected(sel,hook,mode,l,irq)
                    entry,stop=entry_stop(l,hook,mode)
                    # IRQ intentionally inside zero-write span for normal /
                    # fatal success; before short trap for rejected calls.
                    trigger=50 if mode<2 else 40 if mode==6 else 35 if mode in (7,8) else 3
                    assert set(init)==set(end)
                    f.write(f'{sel} {hook} {mode} {irq} {trigger} {entry} {stop} {len(init)}\n')
                    for a in sorted(init):f.write(f'{a} {init[a]:04x} {end[a]:04x}\n')
            run=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"cases"}',f'+timer={l["TIMER_ISR"][1]}'],capture_output=True,text=True,timeout=420)
            print(run.stdout,end='');print(run.stderr,end='');run.check_returncode()
            profiles.append([dict(zip(FIELDS,map(int,x.split()[1:]))) for x in run.stdout.splitlines() if x.startswith('PERF ')])
    assert len(profiles[0])==len(profiles[1])==len(rows)
    ledger=[]
    for row,a,b in zip(rows,*profiles):
        sel,hook,mode,irq=row
        assert a['case']==b['case'] and a['irq_returns']==b['irq_returns']==irq
        for key in ('bank_stall_clocks','instruction_selector_writes','bank_selector_writes'):assert a[key]==b[key],(row,key,a,b)
        if mode<2 and hook==5:
            assert b['retires']<a['retires']-100 and b['local_writes']<a['local_writes']-50,(row,a,b)
        elif mode in (2,3,4,5,9):
            assert a==b,(row,a,b)
        elif mode<2 or mode==6:
            assert b['retires']==a['retires']+3 and b['local_writes']==a['local_writes'],(row,a,b)
        elif mode in (7,8):
            assert b['retires']==a['retires']+5 and b['local_writes']==a['local_writes'],(row,a,b)
        ledger.append(dict(input=dict(selector=sel,hook=hook,mode=mode,irq=irq),baseline=a,candidate=b))
    assert reports[0]['common_linked_words']-reports[1]['common_linked_words']==206
    if report:report.write_text(json.dumps(dict(schema='atlas-dos-cleanup-cycles-v1',measurement='actual synchronous logical CPU/overlay/bank adapter; deterministic local RAM and timer fixture; no external DDR transactions, no physical board timing',baseline_sha256=hashes[0],candidate_sha256=hashes[1],baseline_common=reports[0]['common_linked_words'],candidate_common=reports[1]['common_linked_words'],rows=ledger),indent=2)+'\n')
    print('PASS paired actual RTL cleanup profiles',len(rows),hashes,reports[1])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.report)

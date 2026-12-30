"""Actual paired linked formatter on synchronous Hack CPU/ROM overlay and timer."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_error_basic_rom import build,HEADLINES
from atlas_dos_revoke_compact import build as prior
from test_atlas_error_basic_rom import Native
from atlas_instruction_image import sha
ROOT=Path(__file__).resolve().parents[1]
def main(a):
    src=profile_source(a.font,True)
    base,_,bl,br,_=prior(src);img,_,l,r,_=build(src)
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);exe=d/'rtl.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_error_basic_rom','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_error_basic_rom.sv')]],check=True)
        profiles=[]
        for candidate,rom,labels in ((False,base,bl),(True,img,l)):
            cases=[(status,line,irq) for status in HEADLINES for line in (1,256) for irq in (0,1)]
            if candidate:cases=[(status,line,irq) for status in list(range(0,14))+[32767,32768,65534,65535] for line in (0,1,2,9,10,99,100,255,256,257,32768,65535) for irq in (0,1)]
            (d/'rom').write_text(''.join(f'{v:04x}\n' for v in struct.unpack(f'<{len(rom)//2}H',rom)))
            with (d/'cases').open('w') as f:
                f.write(str(len(cases))+'\n')
                for status,line,irq in cases:
                    m=Native(rom,labels,status,line);_,n=m.run()
                    f.write(' '.join(map(str,(status,line,irq,n,*m.ram[192:233])))+'\n')
            run=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"cases"}',f'+entry={labels["SB_ERROR"][1]}',f'+stop={labels["SHELL_START_OUTPUT"][1]}',f'+timer={labels["TIMER_ISR"][1]}'],capture_output=True,text=True,timeout=420)
            print(run.stdout,end='');print(run.stderr,end='');run.check_returncode()
            profiles.append({tuple(p[:3]):p[3:] for p in (list(map(int,x.split()[1:])) for x in run.stdout.splitlines() if x.startswith('ERR '))})
        comparisons=[]
        for k,old in profiles[0].items():
            new=profiles[1][k];assert new[0]<old[0] and new[1]<old[1],(k,old,new)
            comparisons.append(dict(status=k[0],line=k[1],irq=k[2],baseline=old,candidate=new))
        assert len(profiles[0])==40 and len(profiles[1])==432
        evidence=dict(schema='atlas-err1-native-formatter-rtl-v1',measurement='actual synchronous Hack CPU and four-page ROM loader, local RAM fixture, timer IRQ; excludes shell console output and program execution',fields=['clocks','retires','read_intents','writes'],baseline_sha256=sha(base),candidate_sha256=sha(img),baseline_cases=len(profiles[0]),candidate_cases=len(profiles[1]),pairs=comparisons,max_candidate=[max(r[j] for r in profiles[1].values()) for j in range(4)])
        assert evidence['max_candidate'][0]<=1700 and evidence['max_candidate'][1]<=830
        assert evidence==json.loads((ROOT/'Spec/atlas_error_basic_rtl_v1.json').read_text()),'fixed actual logical RTL cycle ledger drift'
        if a.report:a.report.write_text(json.dumps(evidence,indent=2)+'\n')
        print('PASS 40 actual paired cold diagnostic RTL profiles;',evidence['max_candidate'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);main(p.parse_args())

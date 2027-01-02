"""Source fit and fixed-target dispatch only; no authorized actor."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_save_scheduler_fit import build,PIN,BASE
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
    for w in range(65536):
        assert (w<=7)==((w&0xfff8)==0)
        first=(w-1)&65535;second=(w+1)&65535
        assert (first==0)==(w==1) and (first!=0 and second==0)==(w==65535)
    _,z=build(a.font);rom,_,labels,report,_=z;iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_native_office_save_scheduler_fit'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n'for w in struct.unpack('<90112H',rom)))
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.READ_PC={labels["ASV_READ"][1]}',f'-P{top}.ENTRY_PC={labels["OPEN_LINK_ENTRY"][1]}',f'-P{top}.SAVE_PC={labels["OFFICE_GATE_ENTRY"][1]}',f'-P{top}.BASE={BASE}','-o',str(d/'rtl'),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv',top+'.sv')]],check=True)
        for case in (0,1,2,65535,65534,32768):
            r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'rtl'),f'+rom={d/"rom"}',f'+case={case}'],capture_output=True,text=True,timeout=60)
            print(r.stdout,end='');assert r.returncode==0,(r.stdout,r.stderr)
    print('PASS exhaustive range/typed token checks 196608 and six actual CPU branch cases, ROM',PIN,'common',report['common_linked_words'])
if __name__=='__main__':main()

"""Actual synchronous CPU and bank-window verification of native alert install."""
import tempfile,subprocess,shutil
from pathlib import Path
from test_atlas_modal_alert import ROOT,SOURCE,first_pass,second_pass,request,Oracle

def main():
    src=['@31','A=M','0;JMP','(RETURN)','@RETURN','0;JMP']+SOURCE.read_text().splitlines()+(ROOT/'Software/os/atlas_modal_alert_install_candidate.asm').read_text().splitlines()+['(INIT)','@17767','D=A','@25648','M=D','@RETURN','0;JMP']
    labels=first_pass(src);sym=labels.copy();words=[int(x,2) for x in second_pass(src,sym)];assert sym==labels
    fixtures=[]
    for a in (0,1):
        for style,lines in ((1,['Hello']),(2,['Delete this file?','Cannot be undone.']),(2,['a'*20]*4)):
            r=request(1,style,lines=lines);o=Oracle(7);assert o.call(r)==1;f=o.stage
            count=4+8*f[0]+f[1];fixtures.append((a,7,0,0,1,r,f))
            for i,v in ((1,0),(count,5),(count+1,0),(2*count,0)):
                fixtures.append((a,7,i,v,1,r,f))
        for variant in (1,2,3,4):fixtures.append((a,7,0,variant,2,r,f))
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(fixtures)}\n')
            for a,g,i,v,w,r,stage in fixtures:
                f.write(f'{a} {g} {i} {v} {w}\n')
                for row in (r,stage):f.write(' '.join(f'{x:04x}' for x in row)+'\n')
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_modal_alert_install.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_modal_alert_install','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+entry={labels["AES_ALERT_CALL"]}',f'+install_pc={labels["AES_ALERT_INSTALL"]}',f'+return_pc={labels["RETURN"]}',f'+init_pc={labels["INIT"]}'],check=True,timeout=240)
if __name__=='__main__':main()

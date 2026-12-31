"""Independent exact one-line config oracle vs actual synchronous IR2 ROM."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main(candidate,out):
    new=(candidate/'instruction_store.rom16le').read_bytes();nl=json.loads((candidate/'labels.json').read_text())
    values=[b'BOOT_MODE=TEXT'+e for e in (b'',b'\n',b'\r\n')]+[b'BOOT_MODE=DESKTOP'+e for e in (b'',b'\n',b'\r\n')]+[b'',b'BOOT_MODE=GUI',b'boot_mode=desktop',b'BOOT_MODE=TEXT\0',b'BOOT_MODE=TEXT\r',b'BOOT_MODE=DESKTOPXX',b'BOOT_MODE=DESKTOP\nBOOT_MODE=TEXT',b'A'*20]
    rows=[]
    for i,value in enumerate(values):
      valid=value in values[:6];pref=int(value in values[3:6]);notice=0 if valid else 1
      for s in (0,1,2,3):rows.append((s,i%2,len(value),pref,notice,0,value))
    rows += [(0,0,17,1,0,1,b'BOOT_MODE=DESKTOP'),(2,0,17,1,0,2,b'BOOT_MODE=DESKTOP')]
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',new)))
        with (d/'cases').open('w') as f:
            f.write(str(len(rows))+'\n')
            for s,i,l,p,n,k,v in rows:f.write(f'{s} {i} {l} {p} {n} {k} '+' '.join(f'{w:04x}' for w in struct.unpack('<10H',v[:20].ljust(20,b'\0')))+'\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_boot_mode_native','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_boot_mode_native.sv')],check=True)
        args={'entry':'BOOT_CONF_PARSE','target':'BOOT_CONF_NEXT','trap':'BOOT_CONF_FATAL','timer':'TIMER_ISR'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"cases"}']+[f'+{k}={nl[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        found=[dict(zip(('row','selector','kind','retires','logical_clocks','stage_reads','irq_returns'),map(int,line.split()[1:]))) for line in r.stdout.splitlines() if line.startswith('BOOT_ROW ')]
        assert len(found)==len(rows);checks=int(next(line.split()[-2] for line in r.stdout.splitlines() if line.startswith('PASS boot parser RTL ')))
        result={'checks':checks,'rows':found}
        if out:out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();main(a.candidate,a.out)

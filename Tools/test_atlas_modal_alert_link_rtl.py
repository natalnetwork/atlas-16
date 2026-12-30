"""Exact linked IR2 shell entry + native stage install, actual CPU/window RTL."""
import argparse,subprocess,tempfile,struct,json,shutil,hashlib
from pathlib import Path
from test_atlas_modal_alert import ROOT,frame_for,pack

def main(dir):
    raw=(dir/'instruction_store.rom16le').read_bytes();l=json.loads((dir/'labels.json').read_text());assert len(raw)==180224
    expected=pack(frame_for(1,['F1: dual-mode view','Esc: close app']))
    rows=[(sel,a,0,0,2) for sel in (0,1,2,3) for a in (0,1)]
    rows += [(0,0,v,0,0) for v in range(1,8)]
    rows += [(sel,a,0,inj,0) for sel,a in ((0,0),(2,1)) for inj in (1,85,86,170)]
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(rows)}\n'+' '.join(f'{x:04x}' for x in expected)+'\n')
            for row in rows:f.write(' '.join(map(str,row))+'\n')
        files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_modal_alert_link.sv']
        subprocess.run(cc+['-g2012','-s','tb_atlas_modal_alert_link','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        args={'entry':'SHELL_APP_KEY','draw':'AES_MODAL_DRAW','abort':'AES_MODAL_ABORT','ret':'KEY_POLL','trap':'AES_MODAL_STOP','fail':'FAIL','timer':'TIMER_ISR'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{k}={l[n][1]}' for k,n in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        ledger=json.loads((ROOT/'Spec/atlas_modal_alert_shell_cycles_v1.json').read_text())
        if hashlib.sha256(raw).hexdigest()==ledger['rom_sha256']:
            fields=('row','original_selector','scenario','injected_transfer','bank_transfers','retirements','timer_returns','logical_clocks')
            actual=[dict(zip(fields,map(int,x.split()[1:]))) for x in r.stdout.splitlines() if x.startswith('AES1B_ROW ')]
            assert actual==ledger['rtl']['rows'],'linked logical cycle budget changed'
            print('PASS pinned linked logical cycle ledger')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);a=p.parse_args();main(a.candidate)

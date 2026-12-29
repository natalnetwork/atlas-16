"""Actual synchronous CPU / bank bridge / bank window + delayed backend."""
import argparse,shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_dos_snapshot import assembled
from test_atlas_dos_snapshot import (fixtures,record,header,req,result,Call,DEFAULT_LEASE,ROOT,MOUNT,CALL,OK,CORRUPT,NO_MOUNT)
from atlasfs import build_image,parse_image
def words(b):return struct.unpack('<'+'H'*(len(b)//2),b)
def hexline(w):return ' '.join(f'{v:04x}' for v in w)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--legacy",action="store_true");args=p.parse_args()
    rom,l=assembled(relocated=not args.legacy);tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    rows=[(im,[(c,0) for c in seq]) for im,seq in fixtures()]
    im=build_image({'AA':b'x'});e=parse_image(im).entries[0]
    # Real external backend fail-stop on write during mount, and read
    # during matched lookup. CPU-only recovery must revoke before use.
    rows.append((im,[(Call(MOUNT,req(),[0]*17,1),1),
                     (Call(CALL,req(1,1,mask='*'),result(CORRUPT)),0),
                     (Call(CALL,req(1,1,mask='*'),result(NO_MOUNT)),0),
                     (Call(MOUNT,req(),result(OK),1),0),
                     (Call(CALL,req(1,1,mask='*'),result(OK,1)),0),
                     (Call(CALL,req(2,1,1),[0]*17),2),
                     (Call(CALL,req(2,1,1),result(CORRUPT)),0),
                     (Call(CALL,req(2,1,1),result(NO_MOUNT)),0)]))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(rows)}\n')
            for im,seq in rows:
                h=header(im);n=h[1];f.write(f'{n} {len(seq)}\n');f.write(hexline(h));f.write(hexline(words(im[512:(n+1)*512])))
                lease=DEFAULT_LEASE
                for c,inject in seq:
                    mode=0 if c.media is None else 1 if c.media else 2
                    a,v=c.local_patch or (0,0)
                    bp=0 if not c.bank_patch else 2 if isinstance(c.bank_patch[0],tuple) else 1
                    f.write(f'{c.entry} {c.reads} {mode} {int(c.lease is not None)} {int(c.pending_lease is not None)} {a} {v} {bp} {c.bad_write} {inject} {c.flip_read}\n')
                    f.write(hexline(c.request));f.write(hexline(c.want))
                    if mode==1:f.write(hexline(words(c.media[512:(n+1)*512])))
                    if c.lease is not None:lease=c.lease;f.write(hexline(lease))
                    if c.pending_lease is not None:lease=c.pending_lease;f.write(hexline(lease))
                    if bp==1:f.write(f'{c.bank_patch[0]} {c.bank_patch[1]:04x}\n')
                    if bp==2:
                        f.write(f'{len(c.bank_patch)}\n')
                        for i,w in c.bank_patch:f.write(f'{i} {w:04x}\n')
                    if c.entry==MOUNT and c.want[0]==OK:
                        es=parse_image(im if c.media is None else c.media).entries
                        f.write(f'{len(es)}\n');f.write(hexline([w for i,e in enumerate(es) for w in record(e,i,lease)]))
        files=('hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_snapshot.sv')
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_snapshot',f'-Ptb_atlas_dos_snapshot.RELOCATED={int(not args.legacy)}','-o',str(d/'tb')]+[str(ROOT/'Hardware'/x) for x in files],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+yield={l["META_YIELD"]}',f'+return={l["META_RETURN"]}'],check=True,timeout=300)
if __name__=='__main__':main()

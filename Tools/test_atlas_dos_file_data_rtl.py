"""Actual RTL CPU + both sector transport modules + real bank bridge/window."""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
from atlas_dos_file_data import assembled,ROOT
from test_atlas_dos_file_data import make_volume,packed_words
from test_atlas_dos_metadata import header

def main(tool):
    rom,l=assembled();im,es=make_volume()
    cases=[]
    def add(size,mode=0,expected=1,requests=None,mutate=None,patch=None):
        e=es[size];meta=[e.first_lba,e.sectors,size&65535,size>>16,e.checksum]
        data=bytearray(e.data.ljust(e.sectors*512,b'\0')) if size<=4096 else bytearray()
        if mutate: data[mutate[0]]^=mutate[1]
        if patch: meta[patch[0]]=patch[1]
        if requests is None:requests=e.sectors if size<=4096 else 0
        cases.append((mode,size,expected,requests,header(im),meta,packed_words(data)))
    for size in es:
        add(size,expected=1 if size<=4096 else 12)
    add(1,1,10,1,(1,1));add(513,1,10,2,(514,1));add(4096,1,10,8,(4095,1))
    add(513,2,13,1);add(513,3,10,1);add(513,4,10,1);add(513,5,10,1);add(513,6,13,1);add(513,7,0,1)
    add(513,10,10,0,patch=(1,1));add(513,11,10,0);add(513,12,14,0);add(513,13,11,0);add(513,14,13,1);add(513,15,10,2)
    if tool:
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hx(x):return ' '.join(f'{w:04x}' for w in x)+'\n'
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for mode,size,status,requests,h,meta,payload in cases:
                f.write(f'{mode} {size} {status} {requests} {len(payload)}\n\n'+hx(h)+hx(meta)+hx(payload))
        files=('hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_sector_mmio.sv','atlas_sector_transport.sv','tb_atlas_dos_file_data.sv')
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_file_data','-o',str(d/'tb')]+[str(ROOT/'Hardware'/x) for x in files],check=True)
        args={'entry':'DATA_ENTRY','return':'DATA_RETURN','yield':'DATA_YIELD','trap':'DATA_TRAP','halentry':'SECTOR_STEP','halreturn':'DATA_HAL_RETURN'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a}={l[b]}' for a,b in args.items()],check=True,timeout=420)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path);a=p.parse_args();main(a.iverilog_root.resolve() if a.iverilog_root else None)

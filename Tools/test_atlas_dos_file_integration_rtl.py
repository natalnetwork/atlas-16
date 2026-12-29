"""Real linked instruction overlay, CPU, bank adapter, sector MMIO/transport."""
import argparse,shutil,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_file_integration import build
from atlasfs import build_image,parse_image
from test_atlas_dos_metadata import header,packed
from test_atlas_dos_snapshot import record
from test_atlas_dos_file_data import packed_words
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool):
    raw,_,l,_,_=build(profile_source(font,True));cases=[]
    def add(size,mode=0,status=1,requests=None,mutate=None):
        disk=build_image({'AA':bytes((x*13)&255 for x in range(size))})
        e=parse_image(disk).entries[0];h=header(disk)
        data=bytearray(e.data.ljust(e.sectors*512,b'\0')) if size<=4096 else bytearray()
        if mutate is not None:data[mutate]^=1
        if requests is None:requests=e.sectors if size<=4096 else 0
        cases.append((size,mode,status,requests,h,packed_words(disk[512:(h[1]+1)*512]),record(e,0),packed(e.name),[e.first_lba,e.sectors,size&65535,size>>16,e.checksum],packed_words(data)))
    for size in (0,1,511,512,513,1025,4096,4097,65536):add(size,status=1 if size<=4096 else 12)
    add(513,1,5,0);add(513,2,5,0);add(513,3,5,0);add(513,4,10,0);add(513,5,10,0);add(513,6,10,1);add(513,7,10,1);add(513,8,10,1);add(513,9,13,1);add(513,10,13,1);add(513,11,10,1);add(513,12,13,1);add(513,13,10,2);add(513,14,10,2,514);add(513,15,0,1)
    if tool:
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        def hx(x):return ' '.join(f'{w:04x}' for w in x)+'\n'
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for i,(size,mode,status,requests,h,media,rec,name,meta,payload) in enumerate(cases):
                f.write(f'{i%4} {mode} {h[1]} 1 {size} {status} {requests}\n'+hx(h)+hx(media)+hx(rec)+hx(name)+hx(meta)+f'{len(payload)}\n'+hx(payload))
        files=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_sector_mmio.sv','atlas_sector_transport.sv','tb_atlas_dos_file_integration.sv')
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_file_integration','-o',str(d/'tb')]+[str(ROOT/'Hardware'/x) for x in files],check=True)
        args={'dir':'DIR_BEGIN','wait':'DIR_WAIT','console':'CONSOLE_STEP','fail':'FAIL','trap':'DOS1D_TRAP','timer':'TIMER_ISR','cold_done':'DOS1D_COLD_DONE','qentry':'DOS1D_CALL_QUERY','qreturn':'DOS1D_AFTER_QUERY','fentry':'DOS1D_CALL_FILE','freturn':'DOS1D_AFTER_FILE','halentry':'SECTOR_STEP','fsentry':'FS_STEP'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a}={l[b][1]}' for a,b in args.items()],check=True,timeout=420)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path);a=p.parse_args();main(a.font,a.iverilog_root.resolve() if a.iverilog_root else None)

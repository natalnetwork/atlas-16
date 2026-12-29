"""Run metadata lifecycle vectors against the actual CPU RTL."""
import shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_dos_metadata import assembled
from test_atlas_dos_metadata import fixtures,header,crc32_words,ROOT

def words(data):return struct.unpack('<'+'H'*(len(data)//2),data)
def hexline(w):return ' '.join(f'{v:04x}' for v in w)+'\n'
def main():
    rom,l=assembled()
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        rows=fixtures()
        with (d/'vectors').open('w') as f:
            f.write(f'{len(rows)}\n')
            for im,calls in rows:
                h=header(im);n=h[1];directory=im[512:(n+1)*512]
                f.write(f'{n} {len(calls)}\n');f.write(hexline(h));f.write(hexline(words(directory)))
                f.write(hexline([w for i in range(n) for w in crc32_words(directory[i*512:(i+1)*512])]))
                for entry,request,want,reads,media,patch in calls:
                    mode=0 if media is None else 1 if media else 2
                    a,v=patch or (0,0)
                    f.write(f'{entry} {reads} {mode} {a} {v}\n')
                    f.write(hexline(request));f.write(hexline(want))
                    if mode==1:f.write(hexline(words(media[512:(n+1)*512])))
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_metadata','-o',str(d/'tb'),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_atlas_dos_metadata.sv')],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+yield={l["META_YIELD"]}',f'+return={l["META_RETURN"]}'],check=True,timeout=240)
if __name__=='__main__':main()

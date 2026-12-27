#!/usr/bin/env python3
"""Real ordered Avalon/sector RTL and C read-only service for PC folder snapshot."""
from pathlib import Path
import tempfile,subprocess,sys,hashlib
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
TOOL=ROOT.parent/'toolchain/iverilog/usr'
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlas_exchange import snapshot_folder
def main():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);src=p/'ATLAS-EXCHANGE';src.mkdir()
        (src/'letter.txt').write_bytes(b'Hello from Windows and Linux!\r\n')
        (src/'bytes.bin').write_bytes(bytes(range(256))*3)
        (src/'empty').touch()
        image=p/'snapshot.atlasfs';snapshot_folder(src,image);before=hashlib.sha256(image.read_bytes()).digest()
        lib=TOOL/'lib/x86_64-linux-gnu/ivl';rtl=p/'rtl.vvp';host=p/'host'
        subprocess.run([str(TOOL/'bin/iverilog'),'-B',str(lib),'-g2005-sv','-s','tb_sector_service_cosim',
                        '-DATLAS_TEST_AVALON_AGENT',str(HW/'hps_extended/atlas_hps_avalon_agent.sv'),'-o',str(rtl),
                        *(str(HW/n) for n in ('atlas_sector_transport.sv','atlas_sector_mmio.sv','tb_sector_service_cosim.sv'))],check=True)
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',str(ROOT/'Tools/test_atlas_exchange_sector_cosim.c'),
                        str(ROOT/'Software/tools/atlas_sector_service.c'),str(ROOT/'Software/tools/atlas_disk_image.c'),'-o',str(host)],check=True)
        r=subprocess.Popen([str(TOOL/'bin/vvp'),'-M',str(lib),str(rtl)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        h=subprocess.Popen([str(host),str(image)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert r.stdin and r.stdout and h.stdin and h.stdout
            for line in h.stdout:
                r.stdin.write(line);r.stdin.flush();reply=r.stdout.readline()
                if not reply.startswith('R '):raise RuntimeError('RTL response '+repr(reply))
                h.stdin.write(reply[2:]);h.stdin.flush()
            assert h.wait(timeout=10)==0
            r.stdin.close();assert r.wait(timeout=10)==0
            assert hashlib.sha256(image.read_bytes()).digest()==before
            print('PASS immutable snapshot SHA256 unchanged')
        finally:
            for proc in (h,r):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()

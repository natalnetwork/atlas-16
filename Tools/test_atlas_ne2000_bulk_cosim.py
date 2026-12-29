"""Actual authorized 3-lane NIC + portable typed C service (offline)."""
import argparse,os,shutil,subprocess,tempfile
from pathlib import Path
from test_ne2000_authorized_remote_frontend import RTL,HW
ROOT=HW.parent
TOOL=ROOT.parent/'toolchain/iverilog/usr'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ratio',type=int,nargs=2);p.add_argument('--sanitize',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='atlas-ne-bulk-cosim-') as td:
        d=Path(td);lib=TOOL/'lib/x86_64-linux-gnu/ivl'
        cc=[str(TOOL/'bin/iverilog'),'-B',str(lib)] if (TOOL/'bin/iverilog').exists() else [shutil.which('iverilog')]
        vm=[str(TOOL/'bin/vvp'),'-M',str(lib)] if (TOOL/'bin/vvp').exists() else [shutil.which('vvp')]
        host=d/'host';src=d/'tb.sv';image=d/'rtl.vvp';top='tb_ne2000_bulk_service_cosim'
        template=(HW/'tb_ne2000_authorized_remote_frontend.sv').read_text()
        marker='    initial begin\n        $readmemh("packet.hex",packet);'
        assert template.count(marker)==1
        src.write_text(template.split(marker)[0].replace('module tb_ne2000_authorized_remote_frontend','module '+top,1)+(HW/'tb_ne2000_bulk_service_cosim_body.svh').read_text())
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT/'Software/tools'),
                        *(['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'] if a.sanitize else []),
                        str(ROOT/'Tools/test_atlas_ne2000_bulk_cosim.c'),str(ROOT/'Software/tools/atlas_ne2000_bulk_service.c'),'-o',str(host)],check=True)
        # Actual Linux ledger allocates nonreused test lifetimes across
        # independent simulated cold boots. No physical provisioning.
        ledger=d/'ledger';ledger.mkdir(mode=0o700)
        alloc=d/'alloc'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT/'Software/tools'),
                        str(ROOT/'Tools/test_atlas_ne2000_lifetime.c'),str(ROOT/'Software/tools/atlas_ne2000_lifetime.c'),
                        '-Wl,--wrap=fsync','-Wl,--wrap=renameat','-o',str(alloc)],check=True)
        subprocess.run([str(alloc),'--fixture-provision',str(ledger)],check=True)
        prior=int('100000003',16)
        for h,v in ([a.ratio] if a.ratio else ((5,7),(7,5),(3,19),(17,3),(5,5),(11,13))):
            lifetime=subprocess.check_output([str(alloc),'--fixture-allocate',str(ledger)],text=True).strip()
            assert int(lifetime,16)==prior+1;prior=int(lifetime,16)
            subprocess.run([*cc,'-g2012','-s',top,f'-P{top}.H={h}',f'-P{top}.D={v}','-o',str(image),
                            *[str(HW/(x+'.sv')) for x in ('atlas_ne2000_authorized_remote_frontend',*RTL)],str(src)],check=True)
            rtl=subprocess.Popen([*vm,str(image),f"+lifetime={lifetime}"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
            cpu=subprocess.Popen([str(host),lifetime],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            try:
                assert rtl.stdin and rtl.stdout and cpu.stdin and cpu.stdout
                for request in cpu.stdout:
                    rtl.stdin.write(request);rtl.stdin.flush();reply=rtl.stdout.readline()
                    if not reply.startswith('R '):raise RuntimeError('RTL protocol failed: '+repr(reply)+' for '+request)
                    cpu.stdin.write(reply[2:]);cpu.stdin.flush()
                if cpu.wait(timeout=10)!=0:raise RuntimeError('C service failed')
                rtl.stdin.close()
                for line in rtl.stdout:print(line,end='')
                if rtl.wait(timeout=10)!=0:raise RuntimeError('RTL failed')
            finally:
                for proc in (cpu,rtl):
                    if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()

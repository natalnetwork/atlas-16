"""Non-ARM targets must never open the full-profile MMIO device."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Software/tools'
with tempfile.TemporaryDirectory() as d:
    p=Path(d); h=p/'rom.h'; h.write_text('static const uint16_t atlas_boot_rom[]={0,0xea87};\n')
    common=['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',
            '-DATLAS_EXPECTED_RBF_SHA256="'+('a'*64)+'"',
            str(src/'atlas_ddr_full_mmio.c'),str(src/'atlas_ddr_full_host.c'),str(src/'atlas_hps_loader.c')]
    uuid='12345678-1234-1234-1234-123456789abc';digest='a'*64
    for writes in (False,True):
        target=p/('boot' if writes else 'probe')
        extra=['-DATLAS_ENABLE_FULL_BOOT','-DATLAS_ROM_HEADER="'+str(h)+'"'] if writes else []
        subprocess.run(common+extra+['-o',str(target)],check=True)
        args=[str(target),'--inspect-full-mailbox',uuid,digest]
        r=subprocess.run(args,capture_output=True,text=True)
        assert r.returncode==3 and 'no MMIO opened' in r.stderr
        args=[str(target),'--boot-confirmed-full',uuid,digest,'--start-guest']
        r=subprocess.run(args,capture_output=True,text=True)
        assert r.returncode==(3 if writes else 2)
        r=subprocess.run(args[:-1],capture_output=True,text=True);assert r.returncode==2
        r=subprocess.run([str(target),'--run-confirmed-r2',uuid,digest,'--erase-verified-atlas-window'],capture_output=True);assert r.returncode==2
    extra=['-DATLAS_ENABLE_FULL_BOOT','-DATLAS_ENABLE_FULL_EXCHANGE','-DATLAS_ROM_HEADER="'+str(h)+'"']
    exchange_sources=[str(src/n) for n in ('atlas_full_mmio_policy.c','atlas_ddr_interactive.c','atlas_ddr_exchange.c','atlas_sector_service.c','atlas_disk_image.c','atlas_linux_mouse.c','atlas_mouse_input.c','atlas_terminal_input.c')]
    target=p/'interactive'
    subprocess.run(common+extra+exchange_sources+['-o',str(target)],check=True)
    args=[str(target),'--boot-confirmed-full',uuid,digest,'--start-exchange','fixture.img','-']
    r=subprocess.run(args,capture_output=True,text=True)
    assert r.returncode==3 and 'ARM HPS' in r.stderr and 'no MMIO opened' in r.stderr
    for bad in (args[:-1],args+['extra'],[str(target),'--start-exchange',uuid,digest,'fixture.img','-']):
        assert subprocess.run(bad,capture_output=True,text=True).returncode==2
    legacy=p/'boot'
    assert subprocess.run([str(legacy),*args[1:]],capture_output=True,text=True).returncode==2
    # Compile-time ARM-gated branch syntax on host only; not a native ARM binary.
    subprocess.run(common+extra+exchange_sources+['-D__arm__','-fsyntax-only'],check=True)
    print('PASS optional interactive CLI closed on non-ARM, exact arguments; ARM branch syntax checked only')
    print('PASS full-profile probe and fixed-ROM boot CLI reject non-ARM targets and wrong scopes')

"""Synthetic source staging/config tests; no actual boot or hardware."""
from pathlib import Path
import tempfile
from prepare_atlas_protected_kernel import integrate,verify_config,REQUIRED,FORBIDDEN,EXPLICIT_DISABLED,DRIVER_FILES

def expect_bad(fn):
    try:fn()
    except (ValueError,OSError):return
    raise AssertionError("unexpected acceptance")

def source(p):
    d=p/'drivers/fpga';d.mkdir(parents=True)
    (d/'Kconfig').write_text('menuconfig FPGA\n\ttristate "FPGA"\nif FPGA\nendif # FPGA\n')
    (d/'Makefile').write_text('obj-$(CONFIG_FPGA) += fpga-mgr.o\n')
    return d

def config():
    return '\n'.join([*(f'CONFIG_{p}=y' for p in REQUIRED),*(f'# CONFIG_{p} is not set' for p in FORBIDDEN),'CONFIG_LOCALVERSION="-Atlas16-protected"'])+'\n'

def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);drivers=root/'driver';drivers.mkdir()
        for name in DRIVER_FILES:(drivers/name).write_text(name+'\n')
        p=root/'kernel';d=source(p)
        out=integrate(p,drivers)
        assert sorted(x.name for x in (d/'atlas16').iterdir())==sorted(DRIVER_FILES)
        assert 'source "drivers/fpga/atlas16/Kconfig"' in (d/'Kconfig').read_text()
        assert 'obj-$(CONFIG_ATLAS16_HPS_TRANSPORT) += atlas16/' in (d/'Makefile').read_text()
        assert len(out['files'])==len(DRIVER_FILES)
        expect_bad(lambda:integrate(p,drivers))
        p=root/'bad';d=source(p);(d/'Kconfig').write_text('different kernel\n');expect_bad(lambda:integrate(p,drivers))
        p=root/'link';source(p)
        original=drivers/DRIVER_FILES[0];original.unlink();original.symlink_to('/etc/passwd')
        expect_bad(lambda:integrate(p,drivers))
        assert not (p/'drivers/fpga/atlas16').exists()
    c=config();assert verify_config(c)['physical_access_allowed'] is False
    for p in REQUIRED:
        expect_bad(lambda p=p:verify_config(c.replace(f'CONFIG_{p}=y\n','')))
        expect_bad(lambda p=p:verify_config(c.replace(f'CONFIG_{p}=y',f'CONFIG_{p}=m')))
    for p in FORBIDDEN:expect_bad(lambda p=p:verify_config(c.replace(f'# CONFIG_{p} is not set',f'CONFIG_{p}=y')))
    for p in EXPLICIT_DISABLED:expect_bad(lambda p=p:verify_config(c.replace(f'# CONFIG_{p} is not set\n','')))
    expect_bad(lambda:verify_config(c+'CONFIG_DEVMEM=y\n'))
    expect_bad(lambda:verify_config(c.replace('"-Atlas16-protected"','"-other"')))
    expect_bad(lambda:verify_config(c,True))
    patched=c+'CONFIG_ATLAS16_SOCFPGA_BRIDGE_READBACK=y\n'
    expect_bad(lambda:verify_config(patched))
    assert verify_config(patched,True)['physical_access_allowed'] is False
    observed=patched+'CONFIG_ATLAS16_ISOLATION_BOOT_OBSERVER=y\n'
    expect_bad(lambda:verify_config(observed,True))
    expect_bad(lambda:verify_config(patched,True,True))
    assert verify_config(observed,True,True)['physical_access_allowed'] is False
    manager=observed+'CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER=y\n'
    expect_bad(lambda:verify_config(manager,True,True))
    expect_bad(lambda:verify_config(observed,True,True,True))
    expect_bad(lambda:verify_config(patched+'CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER=y\n',True,False,True))
    assert verify_config(manager,True,True,True)['physical_access_allowed'] is False
    trial=manager+'CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG=y\nCONFIG_FW_LOADER=y\nCONFIG_EXTRA_FIRMWARE="atlas16-r8-seed3.rbf"\n'
    expect_bad(lambda:verify_config(trial,True,True,True))
    expect_bad(lambda:verify_config(manager,True,True,True,True))
    expect_bad(lambda:verify_config(trial.replace('atlas16-r8-seed3.rbf','other.rbf'),True,True,True,True))
    expect_bad(lambda:verify_config(trial.replace('CONFIG_FW_LOADER=y','CONFIG_FW_LOADER=n'),True,True,True,True))
    expect_bad(lambda:verify_config(manager+'CONFIG_EXTRA_FIRMWARE="atlas16-r8-seed3.rbf"\n',True,True,True))
    assert verify_config(trial,True,True,True,True)['physical_access_allowed'] is False
    gp=trial.replace('atlas16-r8-seed3.rbf','atlas16-r9-gp.rbf')+'CONFIG_ATLAS16_ISOLATED_GP_OBSERVER=y\n'
    assert 'ATLAS16_ISOLATED_GP_OBSERVER' in verify_config(gp,True,True,True,True,True)['required_builtins']
    expect_bad(lambda:verify_config(trial+'CONFIG_ATLAS16_ISOLATED_GP_OBSERVER=y\n',True,True,True,True))
    expect_bad(lambda:verify_config(gp,True,True,True,True))
    expect_bad(lambda:verify_config(gp.replace('atlas16-r9-gp.rbf','atlas16-r8-seed3.rbf'),True,True,True,True,True))
    expect_bad(lambda:verify_config(gp.replace('CONFIG_ATLAS16_ISOLATED_GP_OBSERVER=y','CONFIG_ATLAS16_ISOLATED_GP_OBSERVER=n'),True,True,True,True,True))
    expect_bad(lambda:verify_config(manager,True,True,True,False,True))
    print('PASS',3+2*len(REQUIRED)+len(FORBIDDEN)+len(EXPLICIT_DISABLED)+20,'kernel candidate staging/config negative groups; no physical access')
if __name__=='__main__':main()

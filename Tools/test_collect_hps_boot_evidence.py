#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile,struct
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'Tools/collect_hps_boot_evidence.sh'
with tempfile.TemporaryDirectory() as d:
    root=Path(d)/'fake';dt=root/'sys/firmware/devicetree/base';dt.mkdir(parents=True)
    (dt/'model').write_bytes(b'Terasic DE10-Nano\0');(dt/'compatible').write_bytes(b'terasic,de10-nano\0');(dt/'#address-cells').write_bytes(struct.pack('>I',1));(dt/'#size-cells').write_bytes(struct.pack('>I',1))
    mem=dt/'memory@0';mem.mkdir();(mem/'device_type').write_bytes(b'memory\0');(mem/'reg').write_bytes(struct.pack('>II',0,0x40000000))
    other=dt/'soc'/'ethernet';other.mkdir(parents=True);(other/'mac-address').write_bytes(b'secret');(other/'compatible').write_bytes(b'ethernet\0')
    proc=root/'proc';proc.mkdir();(proc/'cmdline').write_text('mem=896M root=/dev/mmc secret=not-for-evidence');(proc/'iomem').write_text('00000000-37ffffff : System RAM\nsecret unrelated\n')
    chosen=dt/'chosen';chosen.mkdir();(chosen/'atlas16,boot-profile').write_bytes(b'diagnostic-ddr-v1\0')
    (root/'etc').mkdir();(root/'etc/atlas16-boot-profile').write_text('diagnostic-ddr-v1\n')
    fat=root/'media/fat';fat.mkdir(parents=True);(fat/'menu.rbf').write_bytes(b'fake diagnostic')
    (proc/'sys/kernel/random').mkdir(parents=True);(proc/'sys/kernel/random/boot_id').write_text('12345678-1234-1234-1234-123456789abc\n')
    (proc/'11').mkdir();(proc/'11/comm').write_text('MiSTer\n')
    (proc/'22').mkdir();(proc/'22/comm').write_text('private-unrelated-process\n')
    (proc/'meminfo').write_text('MemTotal: 917504 kB\nMemFree: 1 kB\n');out=Path(d)/'out'
    subprocess.run(['sh','-n',str(SCRIPT)],check=True);subprocess.run(['sh',str(SCRIPT),'--fixture',str(root),str(out)],check=True)
    assert (out/'device-tree/memory@0/reg').read_bytes()==(mem/'reg').read_bytes()
    assert not (out/'device-tree/soc/ethernet/mac-address').exists()
    assert (out/'device-tree/chosen/atlas16,boot-profile').read_bytes()==b'diagnostic-ddr-v1\0'
    info=(out/'identity-and-state.txt').read_text()
    assert 'root-profile=diagnostic-ddr-v1' in info and 'mister-process-count=1' in info and 'boot-id=12345678-1234-1234-1234-123456789abc' in info
    assert 'menu-rbf-sha256=' in info and 'private-unrelated-process' not in info

    assert 'secret' not in (out/'identity-and-state.txt').read_text() and 'mem=896M' in (out/'identity-and-state.txt').read_text()
    assert 'secret' not in (out/'iomem-memory.txt').read_text() and 'synthetic-fixture' in (out/'identity-and-state.txt').read_text()
    assert subprocess.run(['sh',str(SCRIPT),'--fixture',str(root),str(out)],capture_output=True).returncode!=0
    (dt/'model').write_bytes(b'wrong board\0');(dt/'compatible').write_bytes(b'wrong,board\0');reject=Path(d)/'reject'
    assert subprocess.run(['sh',str(SCRIPT),'--fixture',str(root),str(reject)],capture_output=True).returncode!=0 and not reject.exists()
print('PASS read-only HPS evidence fixture, identity check, privacy filters, no overwrite')

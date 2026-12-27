import re,tempfile
from pathlib import Path
from build_full_boot_rom_header import build_header
from build_atlas_os_boot import build_boot
with tempfile.TemporaryDirectory() as td:
    p=Path(td);a=p/'one.h';b=p/'two.h'
    n,sha=build_header(a);assert build_header(b)==(n,sha)
    assert a.read_bytes()==b.read_bytes()
    build_boot(p/'native',shell_run=True)
    words=[int(x,16) for x in (p/'native/atlas_boot.hex').read_text().splitlines()]
    output=[int(x,16) for x in re.findall(r'0x[0-9a-f]{4}',a.read_text())]
    assert output==words and len(output)==n
    try:build_header(a)
    except ValueError:pass
    else:raise AssertionError('overwrote ROM')
print('PASS exact deterministic native ROM header, no overwrite')

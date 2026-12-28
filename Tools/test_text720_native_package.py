"""Static source/pin/constraint checks, deterministic new fit-only package."""
from pathlib import Path
import tempfile,re,zipfile
from package_text720_native import package,PREFIX
ROOT=Path(__file__).resolve().parents[1]
old=ROOT/'Hardware/text720_selftest'
new=ROOT/'Hardware/text720_native_selftest'
def pins(s):return re.findall(r'^set_(?:location|instance)_assignment .*?(?:PIN_|IO_STANDARD|FAST_OUTPUT_REGISTER|SYNCHRONIZER_IDENTIFICATION).*$',s,re.M)
assert pins((old/'atlas_text720_diag.qsf').read_text())==pins((new/'atlas_text720_diag.qsf').read_text())
assert (old/'atlas_text720_diag.sdc').read_text().replace('atlas_854_text_mode:text_plane','atlas_720_text_mode:text_plane')==(new/'atlas_text720_diag.sdc').read_text()
assert (old/'atlas_text720_diag.qpf').read_bytes()==(new/'atlas_text720_diag.qpf').read_bytes()
with tempfile.TemporaryDirectory() as td:
    a,b=Path(td)/'a.zip',Path(td)/'b.zip'
    digest,n=package(a);assert package(b)==(digest,n) and a.read_bytes()==b.read_bytes()
    with zipfile.ZipFile(a) as z:
        names=z.namelist()
        assert 'rtl/atlas_720_text_mode.sv' in '\n'.join(names)
        assert not any(n.endswith(('.qip','.sof','.rbf','.pof','.jic')) or '/pll/' in n for n in names)
        assert all(n.startswith(PREFIX) for n in names)
        assert len(z.read(PREFIX+'atlas_native12x21.hex').splitlines())==8192
        assert len(z.read(PREFIX+'rom_test.hex').splitlines())==32768
        assert z.read(PREFIX+'FONT-QUELLE/liberation-mono-2.1.5-bold.ttf')==(ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf').read_bytes()
    print(f'PASS exact R2 pins and SDC except new renderer paths; {n} deterministic source files SHA256 {digest}')

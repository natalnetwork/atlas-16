#!/usr/bin/env python3
"""Package the independently tested native AtlasOS 720p ROM fit-only project."""
import argparse,hashlib,re,tempfile,zipfile
from pathlib import Path
from build_atlas_os_boot import build_boot
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'Hardware/rom720_selftest'
NAME='Atlas16-ROM720-Fit'
FIT_SH="""#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
[[ ! -e Atlas16-ROM720-Evidence.tar.gz && ! -e output_files_ROM720 ]] || { echo "Bitte frisches Projekt verwenden";exit 2; }
Q="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin"
test -x "$Q/quartus_map" && test -f pll/atlas_text_pixel_pll.qip
sha256sum -c SOURCE-SHA256SUMS
set +e
"$Q/quartus_map" atlas_rom720 2>&1 | tee map.log
m=${PIPESTATUS[0]}
printf '%s\\n' "$m" > map.exit-code
if [[ $m == 0 ]]; then
 "$Q/quartus_fit" atlas_rom720 2>&1 | tee fit.log
 f=${PIPESTATUS[0]}
 printf '%s\\n' "$f" > fit.exit-code
 if [[ $f == 0 ]]; then
  "$Q/quartus_sta" atlas_rom720 2>&1 | tee sta.log
  s=${PIPESTATUS[0]}
  printf '%s\\n' "$s" > sta.exit-code
 fi
fi
set -e
files=(SOURCE-SHA256SUMS atlas_rom720.qsf map.log map.exit-code pll)
for f in fit.log fit.exit-code sta.log sta.exit-code output_files_ROM720; do [[ ! -e "$f" ]] || files+=("$f");done
tar -czf Atlas16-ROM720-Evidence.tar.gz "${files[@]}"
echo "Ergebnis: $PWD/Atlas16-ROM720-Evidence.tar.gz"
echo "Keine Programmierung, kein Assembler."
"""
def digest(b):return hashlib.sha256(b).hexdigest()
def package(out):
    if out.exists() or out.is_symlink():raise ValueError('refuse overwrite')
    qsf=(P/'atlas_rom720.qsf').read_text();files={}
    paths=re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$',qsf,re.M)
    assert len(paths)==9
    for s in paths:
        f=(P/s).resolve();name='rtl/'+f.name
        assert name not in files and f.is_file() and f.is_relative_to(ROOT/'Hardware') and 'fixture' not in f.name
        files[name]=f.read_bytes();qsf=qsf.replace('SYSTEMVERILOG_FILE '+s+'\n','SYSTEMVERILOG_FILE '+name+'\n')
    files['atlas_rom720.qsf']=qsf.encode()
    for name in ('atlas_rom720.qpf','atlas_rom720.sdc','START-HIER.txt'):files[name]=(P/name).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);result=build_boot(d,text854=True,monitor=True)
        words=(d/'atlas_boot.hex').read_text().splitlines();assert len(words)==result['rom_words']==12814
        files['rom_test.hex']=('\n'.join(words+['0000']*(32768-len(words)))+'\n').encode()
        files['atlas_native12x21.hex']=(ROOT/'Hardware/experimental/atlas_native12x21.hex').read_bytes()
        for name in ('atlas_boot.asm','atlas_boot.hack','atlas_boot.hex'):files['ROM-QUELLE/'+name]=(d/name).read_bytes()
        files['ROM-SHA256.txt']=f'Native AtlasOS diagnostic shell\nWords={len(words)}\nPadded ROM SHA256={digest(files["rom_test.hex"])}\n'.encode()
    for name in ('Liberation-OFL.txt','README.md','liberation-mono-2.1.5-bold.ttf'):
        files['FONT-QUELLE/'+name]=(ROOT/'Software/fonts'/name).read_bytes()
    files['fit.sh']=FIT_SH.encode()
    files['SOURCE-SHA256SUMS']=''.join(f'{digest(b)}  {n}\n' for n,b in sorted(files.items())).encode()
    assert not any(n.endswith(('.sof','.rbf','.jic','.pof','.qip')) for n in files)
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and all(z.read(NAME+'/'+n)==b for n,b in files.items())
    print(len(files),'verified source files',digest(out.read_bytes()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);package(p.parse_args().out)

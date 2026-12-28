"""Fit-only patch for the already installed TEXT720 project; no PLL changes."""
from pathlib import Path
import argparse,hashlib,tempfile,zipfile
from package_text720_diag import package,PREFIX
FILES=('atlas_text720_diag.qsf','atlas_text720_diag.sdc','rtl/atlas_text720_diag_top.sv')
def build_patch(output):
    output=Path(output)
    with tempfile.TemporaryDirectory() as td:
        full=Path(td)/'full.zip';package(full)
        with zipfile.ZipFile(full) as z:
            contents={name:z.read(PREFIX+name) for name in FILES}
        contents['R2-HINWEIS.txt']=(
            'Atlas16 TEXT720 R2: nur drei Projektdateien ersetzen.\n'
            'In den vorhandenen Projektordner entpacken; pll/ NICHT ändern.\n'
            'Die bisherige 74.242424-MHz PLL weiterverwenden.\n'
            'Die neue SDC wählt den tatsächlichen PLL-Ausgang; nur vier erste\n'
            'CDC-Stufen und zwei asynchrone Reset-Synchronisator-Eingänge\n'
            'werden gezielt ausgenommen. HDMI wird vollständig registriert.\n'
            'Erneut kompilieren, vollständige Reports UND pll archivieren.\n'
            'Keine Programmierfreigabe ohne positive Quartus-Timingprüfung.\n'
        ).encode('utf-8')
        with zipfile.ZipFile(output,'x') as z:
            for name,data in sorted(contents.items()):
                i=zipfile.ZipInfo(name,(2026,12,28,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
        with zipfile.ZipFile(output) as z:
            assert set(z.namelist())==set(contents)
            assert all(z.read(n)==b for n,b in contents.items())
    return hashlib.sha256(output.read_bytes()).hexdigest()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    print('PASS R2 exact three-file patch SHA256',build_patch(a.output))

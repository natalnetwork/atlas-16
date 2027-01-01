#!/usr/bin/env python3
"""Derive fit-only R2 from exact user-tested R1 and its actual vendor PLL.
Vendor output stays in the private user kit, never committed to the repo.
No executable from the evidence archive is loaded or run by this packager.
"""
import argparse,hashlib,tarfile,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
NAME='Atlas16-ROM720-Cold-R2'
OLD='Atlas16-ROM720-Fit/'
ZIP_PIN='82ed9414d27794e17c36042bfcfb3cca666b40a042d186b6cbceb7e2d20ee453'
EVIDENCE_PIN='4d35801ea67968ea596b2106eb2d1b8198cd65ba09448fd7a3acb3bd1add94ae'
PLL_PINS={
 'pll/atlas_text_pixel_pll.qip':'876119b5601358c7870820b3ab3487e2205f7b99856209d35139b5ae98f3cca8',
 'pll/atlas_text_pixel_pll.cmp':'7be76000d6de181ab936fad234028e0ca3584e20526aa20102b47f7d01f4b85f',
 'pll/atlas_text_pixel_pll.v':'7fa5ed225e7fb49991ab1c89bb4d3f7880a67b0f18f3510e6569d0f11d76a1f3',
 'pll/atlas_text_pixel_pll/atlas_text_pixel_pll_0002.qip':'2036edf684a4fb1165ef9540d4bdbd181c9df1899d0b72384b1304518640441f',
 'pll/atlas_text_pixel_pll/atlas_text_pixel_pll_0002.v':'dea6b7432a1f0e267e16576d720d6ae6b47106352cbdfbe19fcaa9f1964da20e'}
EXTRA=('atlas_adv7513_reg_access.sv','atlas_adv7513_cold_policy.sv','atlas_adv7513_cold_hdmi.sv')
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(base,evidence,out):
 assert base.is_file() and sha(base.read_bytes())==ZIP_PIN
 assert evidence.is_file() and sha(evidence.read_bytes())==EVIDENCE_PIN
 assert not out.exists() and not out.is_symlink()
 rows={}
 with zipfile.ZipFile(base) as z:
  assert z.testzip() is None and len(z.namelist())==24
  for n in z.namelist():
   assert n.startswith(OLD) and '..' not in PurePosixPath(n).parts and n[len(OLD):] not in rows
   rows[n[len(OLD):]]=z.read(n)
 old_manifest=rows.pop('SOURCE-SHA256SUMS')
 assert old_manifest==''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with tarfile.open(evidence,'r|gz') as t:
  for m in t:
   if m.name in PLL_PINS:
    assert m.isfile() and m.size<100000 and m.name not in rows
    data=t.extractfile(m).read(m.size+1);assert len(data)==m.size and sha(data)==PLL_PINS[m.name]
    rows[m.name]=data
 assert all(n in rows for n in PLL_PINS)
 rows['rtl/atlas_rom720_top.sv']=(ROOT/'Hardware/rom720_cold_selftest/atlas_rom720_top.sv').read_bytes()
 for n in EXTRA:rows['rtl/'+n]=(ROOT/'Hardware/rom720_selftest'/n).read_bytes()
 old_qsf=rows['atlas_rom720.qsf'];rows['atlas_rom720.qsf']=old_qsf+b''.join(f'\nset_global_assignment -name SYSTEMVERILOG_FILE rtl/{n}'.encode() for n in EXTRA)+b'\n'
 rows['fit.sh']=rows['fit.sh'].replace(b'Atlas16-ROM720-Evidence.tar.gz',b'Atlas16-ROM720-Cold-R2-Evidence.tar.gz')
 rows['START-HIER.txt']=('ATLAS16 ROM720 Cold R2 — isolierter Test, kein vollständiger HPS-Build.\n'
 'Die bereits verwendete echte 74,242424-MHz-Pixel-PLL ist enthalten. Kein erneutes IP-Setup.\n'
 'Neuen Ordner entpacken, im Terminal darin bash fit.sh ausführen.\n'
 'Ergebnis: Atlas16-ROM720-Cold-R2-Evidence.tar.gz in demselben Ordner.\n'
 'Kein Assembler/Programmer bis Auswertung. ROM und Font sind exakt unverändert.\n'
 'LED2 bedeutet jetzt verifiziertes HPD, Power, Monitor Sense und Transmitter-PLL.\n'
 'LED3 meldet Fehler; bei Sink-Verlust wird regelmäßig erneut initialisiert.\n'
 'Dieser Stand ist RTL-geprüft, nicht mehr auf dem Board nachgewiesen.\n').encode()
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 assert not any(n.endswith(('.sof','.rbf','.jic','.pof')) for n in rows)
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and set(z.namelist())=={NAME+'/'+n for n in rows}
  assert all(z.read(NAME+'/'+n)==b for n,b in rows.items())
 print('PASS',len(rows),'verified files, exact original ROM/font and five vendor PLL files',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('evidence',type=Path);p.add_argument('out',type=Path);a=p.parse_args();pack(a.base,a.evidence,a.out)

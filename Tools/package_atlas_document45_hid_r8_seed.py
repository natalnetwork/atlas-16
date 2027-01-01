#!/usr/bin/env python3
"""Controlled R7 placement experiment: seed 2 -> 3, no RTL or SDC change."""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
NAME='Atlas16-Document45-HID-Fit-R8-Seed3'
BASE='885a5add266fc56a5ccaae1de7fc9d0a85ecc295ec670cbb82afe00c6f641203'
EVIDENCE='2bf1dafcf9f24ff104ee59ecb1bc57d12b18b6269a0cbf86e7be9a5fb33f0684'
def package(base,ev,out):
    require(not out.exists() and not out.is_symlink(),'refuse overwrite')
    require(sha(base.read_bytes())==BASE and sha(ev.read_bytes())==EVIDENCE,'wrong exact R7 inputs')
    r=review(ev,base)
    require(r['integrity_ok'] and r['fit_success'] and r['reported_timing_nonnegative'] and r['strict_postfit_clock_proof_required'] and not r['fit_candidate'],'unexpected R7 status')
    rows,manifest=kit_rows(base);rows.pop('SOURCE-SHA256SUMS')
    q=REV+'.qsf';old=rows[q]
    require(old.count(b'set_global_assignment -name SEED 2\n')==1,'expected seed 2')
    rows[q]=old.replace(b'set_global_assignment -name SEED 2\n',b'set_global_assignment -name SEED 3\n')
    require(rows[q].replace(b'set_global_assignment -name SEED 3\n',b'set_global_assignment -name SEED 2\n')==old,'other QSF differences')
    rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R7-Evidence.tar.gz',(NAME+'-Evidence.tar.gz').encode())
    rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R8 – ausschliesslich Placement Seed 3 statt 2. Takt, RTL, SDC, Pinbelegung unveraendert.\nIm frischen Projektordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausfuehrung. Unabhaengige strikte CDC-Pruefung zwingend.\n').encode()
    meta=json.loads(rows['map-review.json'])
    meta['placement_r8_experiment']=dict(r7_kit_sha256=BASE,r7_fit_sha256=EVIDENCE,seed_from=2,seed_to=3,rtl_sdc_clock_unchanged=True,physical_access_allowed=False)
    rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
    require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={q,'build.sh','START-HIER.txt','map-review.json'},'unexpected source change')
    rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(rows.items()):
            i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    new,_=kit_rows(out);require(new==rows,'archive round trip mismatch')
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(out) as z:
            require(z.testzip() is None,'bad archive CRC')
            z.extractall(td)
        p=Path(td)/NAME
        subprocess.run(['python3','verify_source.py'],cwd=p,check=True)
        subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
    print('PASS R8 exact seed-only candidate',sha(out.read_bytes()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('base','ev','out'):p.add_argument(n,type=Path)
    a=p.parse_args();package(a.base,a.ev,a.out)

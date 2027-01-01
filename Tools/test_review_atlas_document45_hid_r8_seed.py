#!/usr/bin/env python3
"""Test exact R7-to-R8 seed experiment kit; arguments are actual issued archives."""
import json,sys,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,sha,REV

def main(r7,r8):
    old,original=kit_rows(r7)
    new,manifest=kit_rows(r8)
    assert set(new)==set(old)
    changed={n for n in original if sha(new[n])!=original[n]}
    assert changed=={REV+'.qsf','build.sh','START-HIER.txt','map-review.json'}
    assert new[REV+'.qsf']==old[REV+'.qsf'].replace(b'SEED 2\n',b'SEED 3\n')
    root='Atlas16-Document45-HID-Fit-R8-Seed3'
    def rejects(label,changes):
        rows={**new,**changes}
        rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items()) if n!='SOURCE-SHA256SUMS').encode()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'mutant.zip'
            with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                for n,b in rows.items(): z.writestr(root+'/'+n,b)
            try:kit_rows(p)
            except ValueError:return
            raise AssertionError('accepted '+label)
    rejects('seed 4',{REV+'.qsf':new[REV+'.qsf'].replace(b'SEED 3\n',b'SEED 4\n')})
    rejects('SDC relaxed',{REV+'.sdc':new[REV+'.sdc'].replace(b'0.25*',b'0.50*')})
    rejects('changed RTL',{'rtl/atlas_sprite_cache.sv':new['rtl/atlas_sprite_cache.sv']+b'\n// changed\n'})
    rejects('changed command',{'build.sh':new['build.sh']+b'\necho unexpected\n'})
    m=json.loads(new['map-review.json']);m['placement_r8_experiment']['physical_access_allowed']=True
    rejects('release claim',{'map-review.json':(json.dumps(m,sort_keys=True,indent=2)+'\n').encode()})
    print('PASS R8 seed-only kit, 5 recomputed-manifest mutants rejected')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

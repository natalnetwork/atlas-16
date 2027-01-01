#!/usr/bin/env python3
"""Stage an exact separate R8-derived GP Qsys source candidate, no device access."""
import argparse,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
PIN='d5058df661c15362d35b61c61390988de0cb6791a8a1d1bb2da674398c445c81'
BASE='Atlas16-Document45-HID-Fit-R8-Seed3'
QSYS='qsys/atlas_file_document_hps.qsys'
GEN='qsys/atlas_file_document_hps/'
QSYS_INFO='qsys/atlas_file_document_hps.sopcinfo'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x: raise ValueError(msg)
def once(b,old,new):
    require(b.count(old)==1,'unexpected source anchor');return b.replace(old,new,1)
def inspect_r8(archive):
    require(archive.is_file() and not archive.is_symlink() and sha(archive.read_bytes())==PIN,'unexpected R8 ZIP')
    rows={}
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==251 and z.testzip() is None,'ZIP inventory')
        for n in z.namelist():
            p=PurePosixPath(n);require(not p.is_absolute() and p.parts[0]==BASE and len(p.parts)>1 and '..' not in p.parts and not n.endswith('/'),'unsafe member')
            rel='/'.join(p.parts[1:]);require(rel not in rows,'duplicate member');rows[rel]=z.read(n)
    mf=rows.pop('SOURCE-SHA256SUMS'); pins=dict((n,h) for h,n in (l.split('  ',1) for l in mf.decode().splitlines()))
    require(len(rows)==250 and set(pins)==set(rows),'source manifest inventory')
    for n,b in rows.items():require(sha(b)==pins[n],'source mismatch '+n)
    return rows
def patch_qsys(b):
    b=once(b,b'<parameter name="GP_Enable" value="false" />',b'<parameter name="GP_Enable" value="true" />')
    anchor=b' <interface name="hps_0_f2h_stm_hw_events" internal="hps_0.f2h_stm_hw_events" type="conduit" dir="end" />\n'
    return once(b,anchor,anchor+b' <interface name="hps_0_h2f_gp" internal="hps_0.h2f_gp" type="conduit" dir="end" />\n')
def stage(archive,dest):
    rows=inspect_r8(archive);require(not dest.exists() and not dest.is_symlink(),'destination exists');dest.mkdir()
    staged={n:b for n,b in rows.items() if not n.startswith(GEN) and n!=QSYS_INFO};staged[QSYS]=patch_qsys(rows[QSYS]);
    # Obsolete baseline runner, manifest-derived retention, and map evidence must not be mistaken for R9 results.
    for n in ('build.sh','verify_source.py','retention.py','map-review.json','START-HIER.txt'): staged.pop(n,None)
    for n,b in staged.items():p=dest/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(b)
    meta={'status':'r9-gp-qsys-source-only','r8_zip_sha256':PIN,'r8_input_files':len(rows),'old_qsys_sha256':sha(rows[QSYS]),'new_qsys_sha256':sha(staged[QSYS]),'preserved':{n:sha(b) for n,b in staged.items() if n!=QSYS},'generated_qsys_removed':sorted(n for n in rows if n.startswith(GEN) or n==QSYS_INFO),'physical_access_allowed':False,'programming_allowed':False}
    (dest/'R9-QSYS-PREFLIGHT.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n');return meta
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();m=stage(a.archive,a.destination);print('PASS exact R8 archive; GP-only Qsys preflight, no generated files inherited',m['new_qsys_sha256'])

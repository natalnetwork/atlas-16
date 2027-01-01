#!/usr/bin/env python3
"""Bind a file-only R9 GP kernel candidate to the actual verified Seed5 fit.
The R8 vendor conversion is carried forward by exact handoff byte identity,
not by assuming an unchanged Qsys parameter. No hardware permissions granted.
"""
import argparse,hashlib,json,re
from pathlib import Path
from review_atlas_r9_gp_timing import review,read_archive,require
from atlas_document45_r8_assembly import HANDOFF,NAMES,ENTITY
from atlas_document45_r8_qts import NEW
from atlas_r8_observer_boot_profile import R5_MANIFEST

FIT='418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7'
ASM='67e5d4a4a2e445c49a57544d5e77f8c00a86b52b1f7219e63e331dbfc29719d7'
R8='562ea4739855b497e58efe9f2c60b775a6d1003c136216abeca7ecfd7bd8ffb9'
SRC='ac64fd862181756763d962b0451f259400ee05c88765f0ba685218dfef5a7ae4'
RBF='Atlas16-R9-GP-Seed5-Compressed-FPP-NOT-FOR-PROGRAMMING.rbf'
RBF_SHA='49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d'
SOF_SHA='c732e83de9a752468b03fae7da5a7b980a04889ace3e97591c86da6355114b85'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,s):
    require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==s,'wrong exact artifact '+p.name)
def rows(b,mode):
    if mode=='manifest':
        return {s.split('  ',1)[1] for s in b.decode().splitlines() if re.fullmatch(r'[0-9a-f]{64}  .+',s)}
    vals=b.decode().splitlines();require(all(s.endswith(': OK') for s in vals),'source/DB check did not pass')
    return {s[:-4] for s in vals}
def bind(fit,assembly,r8,raw_qts,r5_source):
    for p,s in ((fit,FIT),(assembly,ASM),(r8,R8)):pin(p,s)
    r=review(fit,'r9-seed5-coverage');require(r['timing_pass'] and r['gp_pass'],'timing scope not qualified')
    f=read_archive(fit);a=read_archive(assembly);old=read_archive(r8)
    source=f['R9-SEED5-SHA256SUMS'];require(sha(source)==SRC,'wrong source manifest')
    src=rows(source,'manifest');require(len(src)==252,'source coverage mismatch')
    for n in ('source-pre.log','source-copy.log','source-post.log','original-source-post.log'):
        require(rows(a[n],'checks')==src,'unexpected source verification coverage')
    db=rows(a['fitted-db.sha256'],'manifest');require(len(db)==646 and all(n.startswith(('db/','incremental_db/')) for n in db),'fitted DB inventory')
    require(rows(a['db-copy.log'],'checks')==db==rows(a['original-db-post.log'],'checks'),'fitted database mismatch')
    require(b'Command: quartus_asm atlas_document45_hid' in a['asm.log'] and b'Assembler was successful. 0 errors, 1 warning' in a['asm.log'] and b'Warning (11713)' in a['asm.log'],'assembler not qualified')
    require(b'Command: quartus_cpf -c -m FPP -o bitstream_compression=on ' in a['cpf.log'] and b'Convert_programming_file was successful. 0 errors, 0 warnings' in a['cpf.log'],'wrong compressed FPP conversion')
    sof=a['work/output_files_DOCUMENT45_HID/atlas_document45_hid.sof'];rbf=a[RBF]
    require(sha(sof)==SOF_SHA and sha(rbf)==RBF_SHA and len(rbf)==3406608,'wrong assembled images')
    p='work/hps_isw_handoff/'+ENTITY+'/'
    h={n[len(p):]:b for n,b in a.items() if n.startswith(p)}
    old_h={n[len(HANDOFF):]:b for n,b in old.items() if n.startswith(HANDOFF)}
    require(set(h)==NAMES and h==old_h,'R9 HPS handoff differs from R8')
    manifest=r5_source/'atlas-pinned-boot-source.json';pin(manifest,R5_MANIFEST)
    q=json.loads(manifest.read_text())['qts'];require(q['generated_qts_sha256']==NEW,'R8 QTS pin drift')
    for n,s in NEW.items():pin(raw_qts/n,s)
    for n,s in q['normalized_qts_sha256'].items():pin(r5_source/'board/terasic/de10-nano/qts'/n,s)
    e={'status':'r9-isolated-gp-candidate-file-only','timing_pass':True,'gp_pass':True,'qts_matches_r8':True,
       'handoff_files':len(h),'qts_identity_method':'exact prior converter inputs and pinned outputs; no converter rerun',
       'physical_access_allowed':False,'rbf_size':len(rbf),'rbf_sha256':RBF_SHA,'fit_evidence_sha256':FIT,'assembly_evidence_sha256':ASM,'source_manifest_sha256':SRC}
    return e,rbf
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('fit','assembly','r8','raw_qts','r5_source','out'):p.add_argument(n,type=Path)
    a=p.parse_args();out=a.out;require(not out.exists() and not out.is_symlink(),'output exists')
    e,rbf=bind(a.fit,a.assembly,a.r8,a.raw_qts,a.r5_source)
    out.mkdir();(out/RBF).write_bytes(rbf);(out/'r9-evidence.json').write_text(json.dumps(e,indent=2,sort_keys=True)+'\n')
    print(json.dumps(e,sort_keys=True,indent=2))

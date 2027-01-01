#!/usr/bin/env python3
"""Review previously failed QSF postcheck only after exact independent full check.
No unconstrained path waiver or physical authorization.
"""
import argparse,hashlib,json,zipfile
from pathlib import Path
from review_atlas_document_v4_timing import read_archive,review_rows,CHECK,require
from atlas_document_v4_handoff_preflight import review as handoff_review
from package_atlas_document_v4_timing_postcheck import NAME

def sha(b):return hashlib.sha256(b).hexdigest()
def review(actual,kit,postcheck,handoff):
 require(postcheck.is_file() and not postcheck.is_symlink() and 0<postcheck.stat().st_size<=100000,'invalid postcheck file')
 rows=read_archive(actual)
 with zipfile.ZipFile(kit) as z:
  raw=z.read(NAME+'/map-gate.json');gate=json.loads(raw);p=json.loads(z.read(NAME+'/preflight-gate.json'))
 require(gate.get('timing_archive_sha256')==sha(actual.read_bytes()),'timing return differs from postcheck gate')
 require(all(gate['local_evidence_sha256'].get('document_timing_evidence/'+n)==sha(b) for n,b in rows.items()),'timing member hash mismatch')
 old=json.loads(rows['map-gate.json']);metadata=gate['reviewed_qsf_metadata_append']
 require(gate.get('fit_success') is True and gate.get('timing_reports_available') is True and gate.get('physical_access_allowed') is False and gate.get('revision')==old.get('revision'),'invalid gate')
 require(all(gate['local_evidence_sha256'].get(n)==v for n,v in old['local_evidence_sha256'].items()),'earlier gate differs')
 require(p['postcheck_gate_sha256']==sha(raw) and p['pins']['atlas_document_v4_map.qsf']==metadata['observed'],'preflight gate mismatch')
 result=json.loads(postcheck.read_text());expected={'exit_code':0,'stdout':CHECK.decode(),'stderr':''}
 require(result.get('gate_sha256')==sha(raw) and result.get('first')==expected and result.get('second')==expected and result.get('boot_qualified') is False and result.get('physical_access_allowed') is False and result.get('handoff_error') is None,'full independent postcheck failed')
 inv=handoff_review(handoff,p);require(inv==result.get('handoff_manifest'),'handoff inventory mismatch')
 timing=review_rows(rows,old,metadata_postcheck=True)
 return {'timing':timing,'handoff':inv,'physical_access_allowed':False,'boot_qualified':False}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('actual','kit','postcheck','handoff'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(review(a.actual,a.kit,a.postcheck,a.handoff),indent=2,sort_keys=True))

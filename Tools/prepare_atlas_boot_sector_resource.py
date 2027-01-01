#!/usr/bin/env python3
"""Prepare proposed QSR1 sector companion only from matching vendor evidence.

Does not alter existing QMR3, map resources, grant access, or produce a
bitstream. Candidate is unavailable until actual current Qsys/PLL evidence.
"""
import argparse,hashlib,json,struct,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from audit_atlas_boot_sector_resource import check as sector_check,KIT_SHA
from prepare_atlas_document45_hid import generate,TOP,kit_rows
from package_atlas_document45_hid_fit import qmr3 as canonical_qmr3
from review_atlas_document_clock45_qsys import inspect as review_qsys,extract,MODULE
from review_atlas_document_clock45_pll import inspect as review_pll
from atlas_hps_lifetime_map import PORTS

def need(ok,why):
 if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()

def encode_companion(q):
 # Encoding itself may be tested with synthetic QMR3; actual external
 # artifact creation is always behind the independent vendor evidence gate.
 need(len(q)==160 and q[:8]==b'QMR3\x03\x05\x05\0','wrong QMR3 profile')
 need(struct.unpack_from('<II',q,8)==(0xff200000,0x200000),'wrong aperture')
 for i,(ident,_,_,off,n) in enumerate(PORTS):need(struct.unpack_from('<IIII',q,16+i*16)==(ident,off,0xff200000+off,n),'wrong QMR3 resource record')
 need(any(q[96:128]) and any(q[128:160]),'missing inventory/shell digest')
 result=b'QSR1\x01\x06\x05\0'+struct.pack('<8I',0xff200000,0x200000,0x9040,0xff209040,64,0x7ff,0x63f,0x1f0)+bytes(8)+hashlib.sha256(q).digest()+q[96:160]
 need(len(result)==144,'companion extent');return result

def prepare(prior,kit,newqsys,newpll,qmr,out):
 need(not out.exists() and not out.is_symlink(),'refuse overwrite')
 need(qmr.is_file() and not qmr.is_symlink() and qmr.stat().st_size==160,'invalid QMR3 artifact')
 need(sha(kit.read_bytes())==KIT_SHA,'not exact 45 source generation kit')
 qr=review_qsys(prior,newqsys);pr=review_pll(newpll)
 need(qr['generated_profile_metadata_reviewed'] and pr['system_pll_source_checked'] and not qr['physical_access_allowed'] and not pr['physical_access_allowed'],'bad actual generation review')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);c=d/'candidate';generate(kit,c);e=d/'evidence';extract(newqsys,e)
  actual_qmr,windows=canonical_qmr3(e/(MODULE+'.sopcinfo'),qr,(c/'rtl'/TOP).read_bytes());need(actual_qmr==qmr.read_bytes(),'not matching existing exact QMR3')
  raw=(e/(MODULE+'.sopcinfo')).read_bytes();need(b'<!DOCTYPE' not in raw.upper(),'DOCTYPE denied')
  qsource=ET.fromstring(kit_rows(kit)['source/'+MODULE+'.qsys']);resource=sector_check(ET.fromstring(raw),qsource)
  resource.update(actual_45mhz_generation_verified=True,evidence_scope="independently reviewed actual current Qsys and system PLL, not physical access")
  companion=encode_companion(actual_qmr)
  out.mkdir();(out/'qsr1-proposal.bin').write_bytes(companion)
  meta=dict(status='candidate_companion_source_only',physical_access_allowed=False,board_fit_verified=False,provider_qualified=False,qmr3_sha256=sha(actual_qmr),qsr1_sha256=sha(companion),actual_new_qsys_metadata_sha256=sha(raw),pll_review_sha256=sha(json.dumps(pr,sort_keys=True,separators=(',',':')).encode()),resource=resource)
  (out/'qsr1-proposal.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
 print('PASS exact generated source companion proposal; no physical access')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('kit',type=Path);p.add_argument('new_qsys',type=Path);p.add_argument('new_pll',type=Path);p.add_argument('qmr3',type=Path);p.add_argument('output',type=Path);a=p.parse_args();prepare(a.prior,a.kit,a.new_qsys,a.new_pll,a.qmr3,a.output)

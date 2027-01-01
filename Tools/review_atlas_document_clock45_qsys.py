#!/usr/bin/env python3
"""Read generated 45 MHz Qsys evidence; retain the exact HPS peripheral/DDR clocks.
No code from evidence is executed; no board access authorized.
"""
import argparse,hashlib,json,tarfile,tempfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from review_document_file_qsys import review as review_structure
from review_full_file_qsys import review as review_full
from prepare_atlas_document_clock45 import sha,need,MODULE
BASE_EVIDENCE='fe4f86815e0c23a3817a21542c1407f33cae40134847304b6020ccf2b097e337'
BASE_META='d62f47993c63c599a5f685deb8d6d09717b8f8eb7e7427733ded62e8ab9d2f35'
SOURCE45='d06221ba805c90e5c93904625fd5f987f2c3aeb1cad946e1831adc283895483d'
def xml(raw):need(b'<!DOCTYPE' not in raw.upper(),'DOCTYPE denied');return ET.fromstring(raw)
def key(e):return (e.tag,e.get('name') or (e.findtext('name') if e.tag in ('assignment','module','interface','connection') else '') or '')
def inventory(root):
 values={}
 for m in root.findall('module'):
  module=key(m)[1];need(module,'unnamed module')
  for parent,prefix in [(m,(module,''))]+[(it,(module,key(it)[1])) for it in m.findall('interface')]:
   for e in parent:
    if e.tag not in ('parameter','assignment'):continue
    v=e.findtext('value');n=key(e)[1]
    if v is not None and n:
     k=(*prefix,e.tag,n);need(k not in values,'duplicate generated metadata key '+str(k));values[k]=v
 return values
def check_clocks(old,new):
 a,b=inventory(old),inventory(new)
 expected={k for k,v in a.items() if v=='50000000' and k!=('hps_0','','parameter','nand_clk_hz')};need(len(expected)==26,'original fabric frequency inventory changed')
 need(all(b.get(k)=='45000000' for k in expected),'generated 45 MHz fabric metadata missing: '+str([k for k in sorted(expected) if b.get(k)!='45000000']))
 keep={('hps_0','','parameter','nand_clk_hz'):'50000000',('hps_0','','parameter','MEM_CLK_FREQ'):'400.0',('hps_0','','parameter','REF_CLK_FREQ'):'25.0',('hps_0','','parameter','PLL_ADDR_CMD_CLK_FREQ'):'400.0'}
 need(all(a.get(k)==b.get(k)==v for k,v in keep.items()),'hard HPS/DDR clock changed')
 # Every old exact-50M field is accounted for. No unexplained new nominal fabric rate.
 need({k for k,v in b.items() if v=='50000000'}=={('hps_0','','parameter','nand_clk_hz')},'unexpected residual or extra 50 MHz metadata')
 return dict(fabric_clock_fields=len(expected),unchanged_hps_nand_hz=50000000,unchanged_ddr_ref_mhz=25,unchanged_ddr_mhz=400)
def extract(archive,dest):
 need(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=100000000,'archive bound')
 seen=set();total=0;dest.mkdir()
 with tarfile.open(archive,'r|gz') as t:
  for i,m in enumerate(t):
   raw=m.name
   while raw.startswith('./'):raw=raw[2:]
   if not raw and m.isdir():continue
   p=PurePosixPath(raw);n=str(p);need(i<25000 and not p.is_absolute() and '..' not in p.parts and n not in seen and (m.isfile() or m.isdir()),'unsafe archive');seen.add(n);total+=m.size;need(0<=m.size<=30_000_000 and total<=100_000_000,'archive bound')
   if m.isdir():continue
   f=t.extractfile(m);b=f.read(m.size+1);need(len(b)==m.size,'truncated archive');o=dest/n;o.parent.mkdir(parents=True,exist_ok=True);o.write_bytes(b)
def inspect(prior,new):
 need(sha(prior.read_bytes())==BASE_EVIDENCE,'not exact 50MHz Qsys baseline')
 with tarfile.open(prior,'r:gz') as t:raw=t.extractfile('./'+MODULE+'.sopcinfo').read()
 need(sha(raw)==BASE_META,'wrong original metadata')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)/'evidence';extract(new,d);need((d/'qsys-generate.exit-code').read_text().strip()=='0','Qsys did not generate successfully');need(sha((d/(MODULE+'.qsys')).read_bytes())==SOURCE45,'not exact 45MHz source')
  m=d/(MODULE+'.sopcinfo');v=d/MODULE/'synthesis'/(MODULE+'.v');clocks=check_clocks(xml(raw),xml(m.read_bytes()));structure=review_structure(m,v);inventory_review=review_full(d,document45=True)
  return dict(clocks=clocks,structure=structure,full_inventory=inventory_review,generated_profile_metadata_reviewed=True,generated_qip_and_handoff_review_required=True,board_fit_verified=False,physical_access_allowed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('prior',type=Path);p.add_argument('new',type=Path);a=p.parse_args();print(json.dumps(inspect(a.prior,a.new),indent=2,sort_keys=True))

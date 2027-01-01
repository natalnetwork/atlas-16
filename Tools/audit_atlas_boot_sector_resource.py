#!/usr/bin/env python3
"""Read-only sector subwindow audit across old generated and new source maps.

No QMR extension or physical mapping. Old actual Qsys evidence is not a
new generated 45 MHz resource proof. Restricted typed KIO binding is future.
"""
import argparse,hashlib,json,tarfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_atlas_document45_hid import kit_rows
from review_overlay_qsys_files import MAPS,iface,map_block,bounds,props,port_roles
from atlas_hps_lifetime_map import protected_aperture,PORTS
OLD_SHA='fe4f86815e0c23a3817a21542c1407f33cae40134847304b6020ccf2b097e337'
KIT_SHA='262572042b55fdee318f8dc53192a65526a79e817ebae977d048cb588f5f6c11'
ENDPOINT='extended_mailbox.slave';REL=0x9000;PARENT=128;SECTOR_OFFSET=64;SECTOR_SPAN=64

def need(ok,why):
 if not ok:raise ValueError(why)

def check(r,q):
 base,span=protected_aperture(r)
 observed=[]
 for m in r.findall('.//module'):
  for i in m.findall('interface'):
   entries=[b for b in i.findall('memoryBlock') if b.findtext('name')==ENDPOINT]
   if entries:
    need(len(entries)==1,'duplicate mailbox alias');observed.append((m.get('name'),i.get('name')))
 need(sorted(observed)==sorted((*MAPS,('mm_bridge_0','m0'))),'unexpected legacy mailbox address-map view')
 need(bounds(map_block(iface(r,'mm_bridge_0','m0'),ENDPOINT))==(REL,PARENT),'bridge mailbox extent differs')
 for idx,(m,i) in enumerate(MAPS):need(bounds(map_block(iface(r,m,i),ENDPOINT))==(REL+(base if idx>=2 else 0),PARENT),'legacy mailbox extent differs')
 ag=iface(r,'extended_mailbox','slave');p=props(ag);ports=port_roles(ag)
 need(all(p.get(k)==v for k,v in {'addressUnits':'WORDS','addressSpan':'32','bitsPerSymbol':'8','isBigEndian':'false','maximumPendingReadTransactions':'1','maximumPendingWriteTransactions':'1'}.items()),'legacy Avalon protocol changed')
 need(ports=={'address':('Input',5),'writedata':('Input',32),'byteenable':('Input',4),'read':('Input',1),'write':('Input',1),'waitrequest':('Output',1),'readdata':('Output',32),'readdatavalid':('Output',1),'writeresponsevalid':('Output',1),'response':('Output',2)},'legacy Avalon ports changed')
 connections=[c for c in q.findall('connection') if c.get('end')==ENDPOINT and c.get('kind')=='avalon']
 need(len(connections)==1 and connections[0].get('start')=='mm_bridge_0.m0','source mailbox map missing/ambiguous')
 address=connections[0].findall("parameter[@name='baseAddress']")
 need(len(address)==1 and int(address[0].get('value'),0)==REL,'45 MHz source legacy base changed')
 module=q.findall("module[@name='extended_mailbox']");need(len(module)==1 and module[0].get('kind')=='atlas_hps_avalon_agent_pointer' and module[0].get('enabled')=='1','45 MHz source agent changed')
 relative=REL+SECTOR_OFFSET
 need(relative%SECTOR_SPAN==0 and SECTOR_OFFSET+SECTOR_SPAN==PARENT and relative+SECTOR_SPAN<=span,'sector subwindow extent')
 for _,_,_,off,n in PORTS:need(relative+SECTOR_SPAN<=off or off+n<=relative,'sector resource overlaps an existing protected window')
 return dict(prior_generated_aperture_base=hex(base),prior_legacy_mailbox_relative=hex(REL),prior_legacy_mailbox_span=PARENT,
  candidate_sector_relative=hex(relative),candidate_sector_span=SECTOR_SPAN,prior_generated_candidate_cpu_base=hex(base+relative),
  allowed_word_offsets=[hex(n) for n in range(0x10,0x1b)],reserved_word_offsets=[hex(n) for n in range(0x1b,0x20)],
  physical_access_allowed=False,actual_45mhz_generation_verified=False,qmr3_unchanged=True)

def run(archive,kit):
 need(hashlib.sha256(archive.read_bytes()).hexdigest()==OLD_SHA,'wrong prior actual evidence')
 need(hashlib.sha256(kit.read_bytes()).hexdigest()==KIT_SHA,'wrong 45 MHz source kit')
 with tarfile.open(archive,'r:gz') as t:
  name=[m for m in t if m.name.lstrip('./')=='atlas_file_document_hps.sopcinfo' and m.isfile()]
  need(len(name)==1,'missing metadata');r=ET.fromstring(t.extractfile(name[0]).read())
 rows=kit_rows(kit);q=ET.fromstring(rows['source/atlas_file_document_hps.qsys']);result=check(r,q)
 # Deliberately change each independently bound property.
 for kind in ('relative','absolute','span','alias','ports','source','agent'):
  a=ET.fromstring(ET.tostring(r));b=ET.fromstring(ET.tostring(q))
  if kind=='relative':map_block(iface(a,*MAPS[0]),ENDPOINT).find('baseAddress').text='0x9080'
  if kind=='absolute':map_block(iface(a,*MAPS[2]),ENDPOINT).find('baseAddress').text='0xff209080'
  if kind=='span':map_block(iface(a,*MAPS[0]),ENDPOINT).find('span').text='0x100'
  if kind=='alias':iface(a,*MAPS[0]).append(ET.fromstring(ET.tostring(map_block(iface(a,*MAPS[0]),ENDPOINT))))
  if kind=='ports':next(p for p in iface(a,'extended_mailbox','slave').findall('port') if p.findtext('role')=='address').find('width').text='6'
  if kind=='source':next(c for c in b.findall('connection') if c.get('end')==ENDPOINT and c.get('kind')=='avalon').find("parameter[@name='baseAddress']").set('value','0x9080')
  if kind=='agent':b.find("module[@name='extended_mailbox']").set('kind','wrong')
  try:check(a,b)
  except (ValueError,AssertionError):pass
  else:raise AssertionError('unsafe map accepted: '+kind)
 result['rejected_mutations']=7;print(json.dumps(result,indent=2));print('PASS exact old generated map and current source-only sector subwindow proposal; no physical access')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('old_evidence',type=Path);p.add_argument('source_kit',type=Path);a=p.parse_args();run(a.old_evidence,a.source_kit)

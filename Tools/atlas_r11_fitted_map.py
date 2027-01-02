#!/usr/bin/env python3
"""Offline exact R9 fitted LW routing inventory, not runtime aperture authority."""
import argparse,hashlib,json,tarfile,xml.etree.ElementTree as ET
from pathlib import Path
PINS=('da61f2ecef341d2e0f465319c065f2f2b49e1df979c6bf4f664c96f2317953ab',
      '418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7',
      '67e5d4a4a2e445c49a57544d5e77f8c00a86b52b1f7219e63e331dbfc29719d7')
RBF='49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d'
Q='qsys/atlas_file_document_hps.qsys';S='qsys/atlas_file_document_hps.sopcinfo'
DIRECT={'mm_bridge_0.s0':0,'overlay_ingress.slave':0x40000,'file_windows.afsb':0x40400,
 'file_windows.afge':0x40800,'file_admin_window.slave':0x40880,'file_adw_window.slave':0x40900}
CHILD={'jtag_uart.avalon_jtag_slave':0x2000,'ILC.avalon_slave':0x30000,
 'sysid_qsys.control_slave':0x1000,'led_pio.s1':0x3000,'dipsw_pio.s1':0x4000,
 'button_pio.s1':0x5000,'extended_mailbox.slave':0x9000}
SPAN={'mm_bridge_0.s0':0x40000,'overlay_ingress.slave':0x100,'file_windows.afsb':0x400,
 'file_windows.afge':0x80,'file_admin_window.slave':0x80,'file_adw_window.slave':0x80,
 'jtag_uart.avalon_jtag_slave':8,'ILC.avalon_slave':0x100,'sysid_qsys.control_slave':8,
 'led_pio.s1':16,'dipsw_pio.s1':16,'button_pio.s1':16,'extended_mailbox.slave':0x80}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def member(t,name,limit):
 m=t.getmember(name);require(m.isfile() and m.size<=limit,'invalid member '+name)
 return t.extractfile(m).read()
def routes(t,origin):
 out={}
 for c in t.findall('connection'):
  if c.get('kind')!='avalon' or c.get('start')!=origin:continue
  target=c.get('end');require(target not in out,'duplicate route '+target)
  def prop(name):
   n=c.find("parameter[@name='"+name+"']")
   require(n is not None,'missing route prop '+name)
   return n.get('value') or n.findtext('value')
  require(prop('defaultConnection')=='false','default slave route')
  out[target]=int(prop('baseAddress'),0)
 return out
def audit(q,s):
 for root,origin in ((q,'hps_0.h2f_lw_axi_master'),(s,'hps_0_bridges.h2f_lw')):
  require(routes(root,origin)==DIRECT,'direct LW route divergence')
  require(routes(root,'mm_bridge_0.m0')==CHILD,'bridged LW route divergence')
  require(not routes(root,'hps_0.h2f_axi_master'),'unexpected full H2F route')
 for name,span in SPAN.items():
  mod,iface=name.split('.')
  m=s.find("module[@name='"+mod+"']");require(m is not None,'missing endpoint '+name)
  i=m.find("interface[@name='"+iface+"']");require(i is not None,'missing interface '+name)
  ports={p.findtext('role'):int(p.findtext('width')) for p in i.findall('port')}
  units=i.find("parameter[@name='addressUnits']").findtext('value')
  require(ports.get('readdata')==32 and ports.get('writedata',32)==32,'word width '+name)
  require(units==('SYMBOLS' if name=='mm_bridge_0.s0' else 'WORDS'),'address units '+name)
  require((1<<ports['address'])*(1 if units=='SYMBOLS' else 4)==span,'address extent '+name)
 rows={k:(v,SPAN[k]) for k,v in (DIRECT|CHILD).items() if k!='mm_bridge_0.s0'}
 require(all(v+SPAN[k]<=SPAN['mm_bridge_0.s0'] for k,v in CHILD.items()),'bridge range escape')
 ordered=sorted(rows.values())
 require(all(a+n<=b for (a,n),(b,_) in zip(ordered,ordered[1:])),'overlap')
 require(all(b+n<=0x200000 for b,n in ordered),'LW range escape')
 return rows
def load(g,f,a):
 for p,h in zip((g,f,a),PINS):require(sha(p.read_bytes())==h,'wrong exact R9 archive')
 with tarfile.open(g) as t:q,s=member(t,Q,2**20),member(t,S,16*2**20)
 with tarfile.open(f) as t:
  manifest=dict((n,h) for h,n in (ln.split(maxsplit=1) for ln in member(t,'R9-SEED5-SHA256SUMS',2**20).decode().splitlines()))
  require(manifest[Q]==sha(q) and manifest[S]==sha(s),'fitted source mismatch')
  binding=json.loads(member(t,'R9-BINDING.json',10000))
  require(binding['generated_evidence_sha256']==PINS[0],'generation mismatch')
  for n in ('seed5-source-after-fit.log',):
   log=member(t,n,2**20).decode();require(all(x+': OK' in log for x in (Q,S)),'fit source not verified')
 with tarfile.open(a) as t:
  data=member(t,'Atlas16-R9-GP-Seed5-Compressed-FPP-NOT-FOR-PROGRAMMING.rbf',8*2**20)
  require(sha(data)==RBF and len(data)==3406608,'RBF mismatch')
  for n in ('source-pre.log','source-post.log','original-source-post.log'):
   log=member(t,n,2**20).decode();require(all(x+': OK' in log for x in (Q,S)),'assembly source not verified')
 rec={'profile':'R9-SEED5-LW-MAP','archive_sha256':PINS,'qsys_sha256':sha(q),
      'sopcinfo_sha256':sha(s),'rbf_sha256':RBF,'physical_access_allowed':False,
      'runtime_no_aperture_qualified':False}
 return ET.fromstring(q),ET.fromstring(s),rec
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('generated','fit','assembly'):p.add_argument(n,type=Path)
 a=p.parse_args();q,s,r=load(*vars(a).values());r['offsets_and_size']=audit(q,s);print(json.dumps(r,indent=2,sort_keys=True))

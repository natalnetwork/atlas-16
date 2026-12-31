"""Proposed ADW1 Qsys source extension only, NO board shell/project.
The board-side trusted component and driver remain separate gates.
"""
import argparse,hashlib,json,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_admin_profile import derive as prior,MODULE as OLD,COMPONENT
from review_atlas_adw1_aperture import OFFSET,SPAN,EXISTING
MODULE='atlas_file_document_hps'
INSTANCE='file_adw_window'
EXPORT='file_adw'
def need(ok,message):
 if not ok:raise ValueError(message)
def raw(el):return ET.tostring(el,encoding='utf-8')
def keyed(root,tag,key):
 found=root.findall(tag);rows={key(e):raw(e) for e in found}
 need(len(rows)==len(found),'duplicate '+tag);return rows
def review(old,new):
 need(old.tag==new.tag and old.attrib==new.attrib,"root metadata changed")
 # Only projectName may differ outside the three audited object kinds.
 def globals(root):
  out=[]
  for e in root:
   if e.tag in ('module','interface','connection'):continue
   if e.tag=='parameter' and e.get('name')=='projectName':continue
   out.append(raw(e))
  return out
 need(globals(old)==globals(new),"unrelated Qsys metadata changed")
 need( new.find("parameter[@name='projectName']") is None or
       new.find("parameter[@name='projectName']").text==MODULE+'.qpf',"project name mismatch")
 need(OFFSET==0x40900 and SPAN==128 and OFFSET%SPAN==0,'relative proposal not reviewed')
 for start,span in EXISTING.values():need(start+span<=OFFSET or start>=OFFSET+SPAN,'overlap with existing window')
 bm=keyed(old,'module',lambda e:e.get('name'));nm=keyed(new,'module',lambda e:e.get('name'))
 need(set(nm)==set(bm)|{INSTANCE} and all(nm[k]==v for k,v in bm.items()),'prior modules changed')
 m=new.find(f"module[@name='{INSTANCE}']")
 need(m.attrib=={'name':INSTANCE,'kind':COMPONENT,'version':'1.0','enabled':'1'} and len(m)==0,'unexpected ADW conduit')
 be=keyed(old,'interface',lambda e:e.get('name'));ne=keyed(new,'interface',lambda e:e.get('name'))
 need(set(ne)==set(be)|{EXPORT} and all(ne[k]==v for k,v in be.items()),'prior/new export mismatch')
 need(new.find(f"interface[@name='{EXPORT}']").attrib=={'name':EXPORT,'internal':INSTANCE+'.device','type':'conduit','dir':'end'},'invalid ADW export')
 key=lambda e:(e.get('kind'),e.get('start'),e.get('end'))
 bc=keyed(old,'connection',key);nc=keyed(new,'connection',key)
 expected={('avalon','hps_0.h2f_lw_axi_master',INSTANCE+'.slave'),
           ('clock','clk_0.clk',INSTANCE+'.clock_sink'),
           ('reset','clk_0.clk_reset',INSTANCE+'.reset_sink'),
           ('reset','hps_0.h2f_reset',INSTANCE+'.reset_sink')}
 need(set(nc)==set(bc)|expected and all(nc[k]==v for k,v in bc.items()),'prior/new connections mismatch')
 for c in new.findall('connection'):
  if key(c) not in expected:continue
  need(c.get('version')=='25.1','connection version mismatch')
  if c.get('kind')=='avalon':
   params={p.get('name'):p.get('value') for p in c.findall('parameter')}
   need(params=={'arbitrationPriority':'1','baseAddress':f'0x{OFFSET:08x}','defaultConnection':'false'} and len(c)==3,'ADW address mismatch')
  else:need(len(c)==0,'unexpected clock/reset parameters')
 return True
def derive(destination):
 dest=Path(destination).absolute()
 if dest.exists():raise FileExistsError(dest)
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='atlas-adw-qsys-',dir=dest.parent) as tmp:
  base=Path(tmp)/'old';prior(base)
  oldfile=base/(OLD+'.qsys');old_raw=oldfile.read_bytes()
  root=ET.fromstring(old_raw);new=ET.fromstring(old_raw)
  new.insert(list(new).index(new.find('connection')),ET.Element('module',{'name':INSTANCE,'kind':COMPONENT,'version':'1.0','enabled':'1'}))
  new.insert(list(new).index(new.find('module')),ET.Element('interface',{'name':EXPORT,'internal':INSTANCE+'.device','type':'conduit','dir':'end'}))
  for kind,start,end in (('avalon','hps_0.h2f_lw_axi_master',INSTANCE+'.slave'),('clock','clk_0.clk',INSTANCE+'.clock_sink'),('reset','clk_0.clk_reset',INSTANCE+'.reset_sink'),('reset','hps_0.h2f_reset',INSTANCE+'.reset_sink')):
   c=ET.Element('connection',{'kind':kind,'version':'25.1','start':start,'end':end});new.insert(list(new).index(new.find('interconnectRequirement')),c)
   if kind=='avalon':
    for k,v in (('arbitrationPriority','1'),('baseAddress',f'0x{OFFSET:08x}'),('defaultConnection','false')):ET.SubElement(c,'parameter',{'name':k,'value':v})
  for p in new.findall('parameter'):
   if p.get('name')=='projectName':p.text=MODULE+'.qpf'
  review(root,new)
  dest.mkdir();out=dest/(MODULE+'.qsys');ET.ElementTree(new).write(out,encoding='UTF-8',xml_declaration=True)
  review(root,ET.parse(out).getroot())
  tcl=(base/'ip'/COMPONENT/(COMPONENT+'_hw.tcl')).read_text()
  for statement in ('set_interface_property slave addressUnits WORDS','add_interface_port slave h_address address Input 5',
        'set_interface_property slave associatedClock clock_sink','set_interface_property slave associatedReset reset_sink'):
   need(tcl.splitlines().count(statement)==1,'ADW conduit source mismatch: '+statement)
  # Copy only project-authored Qsys IP files, not prior board top,
  # supervisor, or a runnable fit/programming project.
  shutil.copytree(base/'ip',dest/'ip')
  data={'status':'proposed_source_only','relative_offset_bytes':OFFSET,'span_bytes':SPAN,
        'base_qsys_sha256':hashlib.sha256(old_raw).hexdigest(),'source_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
        'actual_generated_review_complete':False,'board_shell_supplied':False,'privileged_driver_supplied':False,'fit_allowed':False,'physical_access_allowed':False}
  (dest/(MODULE+'_source.json')).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
 print('PASS proposed ADW1 Qsys source only; no board shell, fit or hardware access')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args();derive(a.destination)

"""Synthetic full generated document inventory, never vendor evidence."""
import copy,re,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from test_review_admin_file_qsys import fixture as old_fixture
from test_review_file_qsys import MAPS,block,interface
from review_overlay_qsys_files import balanced
from prepare_file_admin_profile import MODULE as PREV,INSTANCE as ADMIN
from prepare_file_document_qsys import MODULE,INSTANCE,COMPONENT,OFFSET,SPAN,EXPORT
from prepare_file_document_board import derive
from review_full_file_qsys import review
def fixture(root,other):
 meta,top,qip,sub=old_fixture(other,other.parent/'base')
 derive(root)
 r=ET.parse(meta).getroot();r.set('name',MODULE);r.set('kind',MODULE)
 component=copy.deepcopy(r.find(f"module[@name='{ADMIN}']"));component.set('name',INSTANCE);r.append(component)
 for mod,iface in MAPS:
  i=interface(r,mod,iface);base=0
  if mod.startswith('hps_0_arm'):
   base=int(next(b for b in i.findall('memoryBlock') if b.findtext('name')=='hps_0_bridges.axi_h2f_lw').findtext('baseAddress'),0)
  block(i,INSTANCE+'.slave',base+OFFSET,SPAN)
 for c in r.findall('connection'):
  if c.get('end','').startswith(ADMIN+'.'):
   n=copy.deepcopy(c);n.set('end',n.get('end').replace(ADMIN,INSTANCE))
   if n.get('kind')=='avalon':n.find("parameter[@name='baseAddress']/value").text=hex(OFFSET)
   r.append(n)
 gen=root/MODULE/'synthesis';gsub=gen/'submodules';gsub.mkdir(parents=True)
 m=root/(MODULE+'.sopcinfo');m.write_bytes(ET.tostring(r))
 s=top.read_text().replace(PREV,MODULE)
 # Copy exactly the previous fixture's independently declared admin
 # roles, replacing only instance/export names.
 a=re.findall(r'(?m)^\s*(?:input|output) wire[^\n]*\bfile_admin_\w+[^\n]*',s)
 assert len(a)==8,a
 exports=[x.strip().rstrip(',').replace('file_admin_',EXPORT+'_') for x in a]
 pos=s.index(');');s=s[:pos].rstrip()+',\n'+',\n'.join(exports)+s[pos:]
 a=re.findall(r'(?m)^\s*wire[^\n]*\bmm_interconnect_0_file_admin_window_slave_\w+;',s);assert len(a)==7,a
 pos=s.index(');')+2;s=s[:pos]+'\n'+'\n'.join(x.strip().replace(ADMIN,INSTANCE) for x in a)+s[pos:]
 mi=re.search(MODULE+r'_mm_interconnect_0 mm_interconnect_0\(',s);_,end=balanced(s,mi.end()-1)
 extra=re.findall(r'\.'+ADMIN+r'_(?:slave_\w+|reset_sink_reset_bridge_in_reset_reset)\([^()]+\)',s[mi.end():end]);assert len(extra)==8,extra
 s=s[:end-1]+',\n'+',\n'.join(x.replace(ADMIN,INSTANCE) for x in extra)+s[end-1:]
 mi=re.search(COMPONENT+' '+ADMIN+r'\(',s);_,end=balanced(s,mi.end()-1)
 chunk=s[mi.start():end+1];assert chunk.endswith(';')
 s=s[:end+1]+'\n'+chunk.replace(COMPONENT,'@@COMPONENT@@').replace(ADMIN,'@@INSTANCE@@').replace('file_admin_',EXPORT+'_').replace('@@INSTANCE@@',INSTANCE).replace('@@COMPONENT@@',COMPONENT)+s[end+1:]
 gtop=gen/(MODULE+'.v');gtop.write_text(s)
 for x in sub.iterdir():shutil.copyfile(x,gsub/x.name)
 gqip=gen/(MODULE+'.qip');gqip.write_text(qip.read_text().replace(PREV,MODULE))
 return m,gtop,gqip,gsub
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);root=d/'candidate';m,v,q,sub=fixture(root,d/'old')
  good=review(root,document=True);assert good['relative_windows']['adw']=={'offset_bytes':OFFSET,'span_bytes':SPAN}
  assert not good['physical_access_allowed'] and not good['authority_proven']
  xm=m.read_bytes();hd=v.read_bytes();count=0
  def reject(label):
   nonlocal count
   try:review(root,document=True)
   except (ValueError,OSError) as exc:assert str(exc),label;count+=1
   else:raise AssertionError(label)
  def xml_mut(fn,label):
   r=ET.fromstring(xm);fn(r);m.write_bytes(ET.tostring(r));reject(label);m.write_bytes(xm)
  def target(r,idx=0):return next(b for b in interface(r,*MAPS[idx]).findall('memoryBlock') if b.findtext('name')==INSTANCE+'.slave')
  xml_mut(lambda r:target(r).find('span').__setattr__('text','64'),'short window')
  xml_mut(lambda r:target(r,2).find('baseAddress').__setattr__('text','0x40900'),'ARM translation')
  xml_mut(lambda r:block(interface(r,'mm_bridge_0','m0'),INSTANCE+'.slave',OFFSET,SPAN),'extra master')
  xml_mut(lambda r:next(x for x in r.findall('connection') if x.get('end')==INSTANCE+'.slave').set('start','mm_bridge_0.m0'),'wrong ingress')
  xml_mut(lambda r:interface(r,INSTANCE,'device').find("port[role='reset']/direction").__setattr__('text','Input'),'reset direction')
  for before,after in [(b'.d_reset(file_adw_reset)',b".d_reset(1'b0)"),(b'.h_read(mm_interconnect_0_file_adw_window_slave_read)',b'.h_read(mm_interconnect_0_file_admin_window_slave_read)'),(b'.file_adw_window_slave_write(mm_interconnect_0_file_adw_window_slave_write)',b'.file_adw_window_slave_write(mm_interconnect_0_file_admin_window_slave_write)'),(b'.file_adw_window_reset_sink_reset_bridge_in_reset_reset(overlay_reset)',b".file_adw_window_reset_sink_reset_bridge_in_reset_reset(1'b0)"),(b'output wire [4:0] file_adw_address',b'output wire [3:0] file_adw_address')]:
   assert before in hd,before;v.write_bytes(hd.replace(before,after,1));reject(str(before));v.write_bytes(hd)
  assert review(root,document=True)==good
  print(f'PASS full synthetic document QIP, prior windows, ADW1, DDR/ATB; {count} defects rejected')
if __name__=='__main__':main()

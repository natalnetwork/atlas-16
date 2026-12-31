"""Use exact user-provided R8 generated metadata; mutate only in memory."""
import argparse,copy,xml.etree.ElementTree as ET
from pathlib import Path
from review_atlas_adw1_aperture import load,review,OFFSET,SPAN,VIEWS
def main():
 p=argparse.ArgumentParser();p.add_argument('sopcinfo',type=Path);a=p.parse_args();root=load(a.sopcinfo);assert len(review(root)['views'])==4
 cases=0
 for m,iface in VIEWS:
  for mode in ('collide','remove-admin','duplicate','changed-afge'):
   r=copy.deepcopy(root);i=r.find(f".//module[@name='{m}']/interface[@name='{iface}']")
   blocks=i.findall('memoryBlock');admin=next(b for b in blocks if b.findtext('name')=='file_admin_window.slave')
   if mode=='collide':
    b=copy.deepcopy(admin);b.find('name').text='unexpected_overlap';b.find('baseAddress').text=str(int(admin.findtext('baseAddress'),0)+128);i.append(b)
   elif mode=='remove-admin':i.remove(admin)
   elif mode=='duplicate':i.append(copy.deepcopy(admin))
   else:next(b for b in blocks if b.findtext('name')=='file_windows.afge').find('span').text='64'
   try:review(r)
   except ValueError:cases+=1
   else:raise AssertionError((m,mode))
 for m,iface in VIEWS[2:]:
  r=copy.deepcopy(root);i=r.find(f".//module[@name='{m}']/interface[@name='{iface}']")
  next(b for b in i.findall('memoryBlock') if b.findtext('name')=='hps_0_bridges.axi_h2f_lw').find('span').text=str(OFFSET)
  try:review(r)
  except ValueError:cases+=1
  else:raise AssertionError(m)
 print('PASS proposed ADW1 aperture, 4 actual map views;',cases,'mutated maps rejected; no actual hardware mapping')
if __name__=='__main__':main()

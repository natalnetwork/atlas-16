#!/usr/bin/env python3
import argparse,copy
from pathlib import Path
from atlas_r11_fitted_map import audit,load
def main():
 p=argparse.ArgumentParser()
 for n in ('generated','fit','assembly'):p.add_argument(n,type=Path)
 a=p.parse_args()
 q,s,r=load(a.generated,a.fit,a.assembly)
 rows=audit(q,s)
 assert len(rows)==12 and rows['file_windows.afsb']==(0x40400,0x400)
 assert not r['physical_access_allowed']
 mutants=[]
 for tree in ('q','s'):
  x,y=copy.deepcopy(q),copy.deepcopy(s)
  z=x if tree=='q' else y
  for c in z.findall('connection'):
   if c.get('end')=='file_windows.afsb' and 'h2f_lw' in c.get('start',''):
    z.remove(c);break
  mutants.append((x,y))
 x,y=copy.deepcopy(q),copy.deepcopy(s)
 for c in x.findall('connection'):
  if c.get('end')=='file_windows.afsb' and 'h2f_lw' in c.get('start',''):
   c.find("parameter[@name='baseAddress']").set('value','0x40900');break
 mutants.append((x,y))
 x,y=copy.deepcopy(q),copy.deepcopy(s)
 for m in y.findall('module'):
  if m.get('name')=='file_windows':
   i=m.find("interface[@name='afsb']")
   for port in i.findall('port'):
    if port.findtext('role')=='address':port.find('width').text='9'
 mutants.append((x,y))
 for x,y in mutants:
  try:audit(x,y)
  except ValueError:pass
  else:raise AssertionError('mutated map accepted')
 print('PASS exact fitted map and',len(mutants),'mutants')
if __name__=='__main__':main()

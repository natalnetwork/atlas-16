#!/usr/bin/env python3
"""Only source staging; independently reject unsafe scope mutations."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
from stage_atlas_r11_reset_observer import plan,OBS,BASE
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('vendor',type=Path);a=p.parse_args()
 old=(a.source/OBS).read_bytes()
 assert hashlib.sha256(old).hexdigest()==BASE
 assert hashlib.sha256(a.vendor.read_bytes()).hexdigest()=='afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805'
 with zipfile.ZipFile(a.vendor) as z:
  raw=z.read(z.namelist()[0]).decode()
 m=list(re.finditer(r'\{"id": "reg-rstmgr-mpumodrst-0xFFD05010"',raw));assert len(m)==1
 row,_=json.JSONDecoder().raw_decode(raw[m[0].start():])
 fields={f['name']:f for f in row['fields']}
 for name,bit,reset in [('cpu1',1,'0x1'),('cpu0',0,'0x0'),('wds',2,'0x0'),('scuper',3,'0x0'),('l2',4,'0x0')]:
  f=fields[name];assert (f['bo'],f['bw'],f['access'],f['reset'])==(bit,1,'RW',reset)
 new,rec=plan(a.source)
 assert b'a[1]!=2u' in new and b'CONFIG_SMP' in new
 assert b'"/cpus/cpu@1"' in new and b'"/pmu@ff111000"' in new
 assert b'r11-lw-control-only-v1' in new and b'num_online_cpus()!=1' in new
 assert b'atlas_lw_diag_kernel_once' not in new
 assert rec['physical_access_allowed'] is False
 assert (a.source/OBS).read_bytes()==old
 print('PASS five official CPU reset fields; R11 source remains read-only and source-bound')
if __name__=='__main__':main()

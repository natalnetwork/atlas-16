#!/usr/bin/env python3
"""Source/CDC-only Document45 R2 Fit candidate after exact actual postcheck."""
import argparse,json,subprocess,tempfile,zipfile,re
from pathlib import Path
from review_atlas_document45_hid_fit import NAME as ORIGINAL,REV,kit_rows,sha
from review_atlas_document45_cdc import review,archive_rows
from review_atlas_afsm_fit_evidence import require
ROOT=Path(__file__).resolve().parents[1]
NAME=ORIGINAL+'-R2'
BASE='38a12e32fb3abe8f504d3369a89c3292f7ed6ee8406cbdc1e5455baa276a0f81'
SPRITE='e4b417226910c34b8336f4726c0fcffa72a98650abb595c2bd872c088da03622'
def sync_targets(rows):
 names=[l.split('\t')[0] for l in rows['register_inventory.tsv'].decode().splitlines()[1:]]
 out=[]
 for n in names:
  field=n.split('|')[-1]
  if 'atlas_vga_frame_mailbox:' in n or 'atlas_854_progress:' in n or 'atlas_854_line_slot:' in n or 'atlas_vga_commit:config_mailbox|' in n or 'atlas_720_display_select:selector|' in n or 'atlas_720_text_mode:text_plane|' in n:
   allowed=re.fullmatch(r'(req_sync|ack_sync|overrun_sync|request_sync)\[[01]\]',field)
  elif 'atlas_sprite_cache:cache|' in n:allowed=re.fullmatch(r'(req1|req2|ack1|ack2)\[[01]\]',field)
  elif 'atlas_irq_vblank:vblank_cross|' in n:allowed=field in ('sync1','sync2')
  elif 'atlas16_top:core|' in n:allowed=re.fullmatch(r'pixel_mode_sync\[[01]\]',field) and n.count('|')==1
  elif 'atlas_native720_hdmi_out:native_output.output_bank|' in n:allowed=re.fullmatch(r'hdmi_ready_sync\[[01]\]',field)
  else:allowed=False
  if allowed:out.append(n)
 require(len(out)==len(set(out)) and len(out)==52,'unexpected synchronizer source inventory '+str(len(out)))
 return sorted(out)
def package(fit_ev,fit_kit,cdc_ev,cdc_kit,observed,postkit,postresult,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(fit_kit.read_bytes())==BASE,'not exact issued first Fit kit')
 r=review(fit_ev,fit_kit,cdc_ev,cdc_kit,[observed,postkit,postresult])
 require(r['reports_complete'] and r.get('independent_metadata_postcheck_verified') is True and not r['prior_fit_candidate'] and not r['physical_access_allowed'],'actual negative path/postcheck prerequisite')
 rows,manifest=kit_rows(fit_kit);rows.pop('SOURCE-SHA256SUMS')
 require(sha(rows['rtl/atlas_sprite_cache.sv'])==SPRITE,'sprite baseline changed')
 rows['rtl/atlas_sprite_cache.sv']=(ROOT/'Hardware/atlas_sprite_cache.sv').read_bytes()
 require(b'captured_valid' in rows['rtl/atlas_sprite_cache.sv'] and sha(rows['rtl/atlas_sprite_cache.sv'])!=SPRITE,'staged metadata source missing')
 sdc=REV+'.sdc';old_sdc=rows[sdc]
 require(b'set_clock_groups' not in old_sdc and b'atlas_d45_apply' not in old_sdc,'unexpected prior SDC')
 rows[sdc]=old_sdc+b'\n'+(ROOT/'Hardware/experimental/atlas_document45_cdc_candidate.tcl').read_bytes()+b'\natlas_d45_apply $sys_name $pix_name\n'
 qsf=REV+'.qsf';old_qsf=rows[qsf];q=old_qsf.decode()
 names=sync_targets(archive_rows(cdc_ev))
 for n in names:
  for k in ('ADV_NETLIST_OPT_METASTABLE_REGS','ANALYZE_METASTABILITY'):
   line=f'set_instance_assignment -name {k} ON -to {n}\n'
   require(line not in q,'previous sync assignment unexpectedly present')
   q+=line
 rows[qsf]=q.encode()
 # Keep the same revision/build flow, but distinguish artifact folder and
 # evidence filename. No changes to pin, PLL, DDR, ROM, Qsys, provider.
 rows['build.sh']=rows['build.sh'].replace((ORIGINAL+'-Evidence.tar.gz').encode(),(NAME+'-Evidence.tar.gz').encode())
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R2 – CDC/Sprite-Cache\nTerminal in diesem separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Programmierung/Assembler; keine physische Freigabe.\n').encode()
 info=json.loads(rows['map-review.json'])
 info['cdc_r2_candidate']=dict(previous_fit_sha256=sha(fit_ev.read_bytes()),previous_cdc_sha256=sha(cdc_ev.read_bytes()),staged_sprite_sha256=sha(rows['rtl/atlas_sprite_cache.sv']),sdc_sha256=sha(rows[sdc]),synchronizer_assignments=len(names)*2,physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(info,sort_keys=True,indent=2)+'\n').encode()
 changed={n for n,b in rows.items() if sha(b)!=manifest[n]}
 require(changed=={'rtl/atlas_sprite_cache.sv',sdc,qsf,'build.sh','START-HIER.txt','map-review.json'},'unexpected R2 delta')
 require(not any(n.endswith(('.sof','.rbf','.jic','.pof')) for n in rows),'bitstream not permitted')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  with zipfile.ZipFile(out) as z:
   require(z.testzip() is None and all(z.read(NAME+'/'+n)==b for n,b in rows.items()),'R2 integrity')
   z.extractall(d)
  p=d/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS actual postcheck-bound R2 candidate',len(rows),'members',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('fit_ev','fit_kit','cdc_ev','cdc_kit','observed','postkit','postresult','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.fit_ev,a.fit_kit,a.cdc_ev,a.cdc_kit,a.observed,a.postkit,a.postresult,a.out)

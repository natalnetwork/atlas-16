#!/usr/bin/env python3
"""Document R6: qualify raw KEY0 only; exact prior seed and source preserved."""
import argparse,io,json,re,subprocess,tempfile,zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2,NAME_R4,NAME_R5,NAME_R6,REV,TOP,MODULE
from package_atlas_document_v4_rebuild_fit import NAME as BUILD,standalone_map_verifier,RUN
from package_atlas_document_v4_fit import VERIFY,SCRIPT
from review_atlas_document_v4_rebuild_fit import review
from review_atlas_document_v4_map import require,manifest
from review_atlas_document_v4_unconstrained import review as review_ucp
from prepare_file_document_qualified_reset_board import qualify,verify
from package_atlas_document_v4_r4 import sha,read_kit
from package_atlas_document_v4_r5 import R4_SHA
from test_hps_ddr_board import declarations
from copy_atlas_document_qsys import copy
NAME=BUILD.replace('R2','R6');MAP_NAME=NAME_R6;RESULT=NAME+'-Evidence.tar.gz'
R5_SHA='60c59aa1ac35ef84a5b58718d164b3c86b6f254fd92289dc3665f370d50a6f4b'
DETAIL_SHA='93c5e5625e795795c292c6d818bba83d845ac4bc4ded44aff3d3183979907b09'
DETAIL_KIT_SHA='abfd00da44c6f0b71595e534fe947667f3219660ea271f1374c6d0d737aa4b33'

def elaborate(files,qsys,iv):
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rtl=d/'rtl';rtl.mkdir();q=d/'qsys';mf=d/'QSYS-SHA256SUMS';mf.write_bytes(files['QSYS-SHA256SUMS']);copy(qsys,q,mf)
  for n,b in files.items():
   if n.startswith('rtl/'):(d/n).write_bytes(b)
  actual=(q/MODULE/'synthesis'/(MODULE+'.v')).read_text();ports=declarations(actual,MODULE);meta=json.loads(files['map-review.json']);require(len(ports)==meta['generated_ports'],'Qsys declaration count changed')
  stub=d/'stub.v';stub.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n')
  cpu=(rtl/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';require(cpu.count(old)==1,'Icarus alias anchor');alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  iv=iv.resolve();sub=q/MODULE/'synthesis/submodules';run=subprocess.run([str(iv/'bin/iverilog'),'-B',str(iv/'lib/x86_64-linux-gnu/ivl'),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',TOP,'-o',str(d/'test.vvp'),str(stub),str(sub/'atlas_ne2000_cdc_mailbox.sv'),*map(str,sorted(p for p in rtl.glob('*.sv') if p.name!='hack_cpu.sv')),str(alias)],text=True,capture_output=True,timeout=120)
  require(run.returncode==0 and not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',run.stderr),run.stderr)

def package(base,fit_archive,detail,detailkit,qsys,iv,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 require(sha(detail.read_bytes())==DETAIL_SHA and sha(detailkit.read_bytes())==DETAIL_KIT_SHA,'wrong actual R4 targeted evidence')
 ucp=review_ucp(detail,detailkit);require(ucp['setup']['input_path_sources']['KEY[0]']==ucp['hold']['input_path_sources']['KEY[0]']==22232,'unexpected actual raw reset inventory')
 want=sha(base.read_bytes());require(want in (R4_SHA,R5_SHA),'not exact delivered R4/R5 base');suffix='R4' if want==R4_SHA else 'R5';profile=NAME_R4 if suffix=='R4' else NAME_R5;seed=2 if suffix=='R4' else 3
 b=read_kit(base,want);fit=review(fit_archive,base,profile).get('fit',{})
 require(all(fit.get(k) for k in ('fit_success','integrity_ok','timing_reports_available','timing_complete','pins_match')) and fit.get('placement_seed')==seed,'not complete exact fitted base')
 with zipfile.ZipFile(io.BytesIO(b)) as z:raw=z.read(BUILD.replace('R2',suffix)+'/source-map-'+suffix.lower()+'.zip')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();require(len(names)==len(set(names)) and all(n.startswith(profile+'/') and '..' not in Path(n).parts for n in names),'bad embedded base names');files={n[len(profile)+1:]:z.read(n) for n in names}
 expected=manifest(files.pop('SOURCE-SHA256SUMS'));require(set(files)==set(expected) and all(sha(v)==expected[n] for n,v in files.items()),'base input hash mismatch')
 key='rtl/'+TOP+'.sv';old=files[key].decode();new=qualify(old);verify(old,new);files[key]=new.encode()
 require('rtl/atlas_board_key_reset.sv' in files and b'set_global_assignment -name SYSTEMVERILOG_FILE rtl/atlas_board_key_reset.sv' in files[REV+'.qsf'],'base qualifier missing from synthesis files')
 collector='collect_atlas_document_qts_bsp.py';old_sha=sha(old.encode()).encode();require(files[collector].count(old_sha)==1,'unexpected collector source pin');files[collector]=files[collector].replace(old_sha,sha(new.encode()).encode(),1)
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==profile and meta.get('placement_seed')==seed,'base profile mismatch');meta.update(kit_name=NAME_R6,placement_seed=seed,key_reset_qualified=True,board_shell_sha256=sha(new.encode()));files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 files['synth.sh']=files['synth.sh'].replace(suffix.encode(),b'R6');files['START-HIER.txt']='ATLAS16 R6 – KEY0 RESET-QUALIFIZIERUNG, KEINE PROGRAMMIERUNG\n'.encode()
 for n,v in files.items():
  if n not in (key,collector,'map-review.json','synth.sh','START-HIER.txt'):require(sha(v)==expected[n],'unexpected source change')
 elaborate(files,qsys,iv)
 files['SOURCE-SHA256SUMS']=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for n,v in sorted(files.items()):z.writestr(NAME_R6+'/'+n,v)
 data=buf.getvalue()
 outer={'source-map-r6.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R6).replace('original R2 kit','original R6 kit').encode(),
        'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R6').encode(),'run.sh':RUN.replace('R2','R6').replace('source-map-r2.zip','source-map-r6.zip').encode(),
        'START-HIER.txt':f'''ATLAS16 R6 – KEY0 RESET-QUALIFIZIERUNG\n\nAus diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nR4: 22.232 von 22.361 offenen Eingangspfaden stammen vom rohen KEY0.\nR6 qualifiziert ausschließlich den Board-Reset, sofortige Assertion,\nFreigabe auf der dritten CLOCK_50-Flanke. Seed {seed} von {suffix} bleibt.\nSDC, Qsys, Pins, Takte und übrige RTL unverändert.\nMap -> Retention-Gate -> Fitter -> TimeQuest.\nErgebnis im selben Ordner: {RESULT}\nKein FPGA-Anschluss, Assembler oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,v in outer.items():z.writestr(NAME+'/'+n,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid kit readback')
 print('PASS R6 exact qualification candidate',out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('base','fit','detail','detailkit','qsys','iv','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.base,a.fit,a.detail,a.detailkit,a.qsys,a.iv,a.out)

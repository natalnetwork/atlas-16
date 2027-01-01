#!/usr/bin/env python3
"""Distinct R3 timing experiment built from exact owner-verified R2 source kit.
Only protected file read operand boundary changes; no constraints/pin/Qsys edits.
Returns fresh gated Map -> Fit -> TimeQuest kit; no programming or boot.
"""
import argparse,hashlib,json,re,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_map import NAME_R2,NAME_R3,REV,TOP,MODULE
from package_atlas_document_v4_fit import VERIFY,SCRIPT
from package_atlas_document_v4_rebuild_fit import NAME as BUILD,standalone_map_verifier,RUN
from review_atlas_document_v4_map import kit_data,require
from review_atlas_document_v4_rebuild_fit import review as fit_review
from test_hps_ddr_board import declarations
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware'
NAME=BUILD.replace('R2','R3');RESULT=NAME+'-Evidence.tar.gz';NEW_MODULE='atlas_file_mmio_read_stability.sv'
def sha(b):return hashlib.sha256(b).hexdigest()
def swap_one(s,a,b):
 require(s.count(a)==1,'missing or ambiguous exact transform');return s.replace(a,b,1)
def map_source(r2,qsys,iverilog,out):
 kit_data(r2)
 with zipfile.ZipFile(r2) as z:files={n[len(NAME_R2)+1:]:z.read(n) for n in z.namelist()}
 require(all(not n.startswith('/') and '..' not in PurePosixPath(n).parts for n in files),'invalid input names')
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==NAME_R2,'not exact R2 kit');require('rtl/'+NEW_MODULE not in files,'R2 contained unexpected pipeline module')
 old_top=files['rtl/'+TOP+'.sv'];new_top=swap_one(old_top,b'.FILE_DOCUMENT_CANDIDATE(1),',b'.FILE_DOCUMENT_CANDIDATE(1),.FILE_DOCUMENT_READ_PIPELINE(1),')
 files['rtl/'+TOP+'.sv']=new_top;files['rtl/atlas16_top.sv']=(HW/'atlas16_top.sv').read_bytes();files['rtl/'+NEW_MODULE]=(HW/NEW_MODULE).read_bytes()
 files[REV+'.qsf']+=f'set_global_assignment -name SYSTEMVERILOG_FILE rtl/{NEW_MODULE}\n'.encode()
 # Re-pin only the generated shell hash, the Qsys HPS source is byte-exact.
 old_sha=sha(old_top).encode();new_sha=sha(new_top).encode();files['collect_atlas_document_qts_bsp.py']=swap_one(files['collect_atlas_document_qts_bsp.py'],old_sha,new_sha)
 meta.update(kit_name=NAME_R3,rtl_files=meta['rtl_files']+1,board_shell_sha256=sha(new_top),read_pipeline_source_sha256=sha(files['rtl/'+NEW_MODULE]),read_pipeline_opt_in=True)
 files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 for n in ('START-HIER.txt','synth.sh'):files[n]=files[n].replace(b'R2',b'R3')
 files.pop('SOURCE-SHA256SUMS');files['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
 # The original owner-generated declaration stub is for structural
 # elaboration only; no hidden vendor implementation is inferred.
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rtl=d/'rtl';rtl.mkdir()
  for n,b in files.items():
   if n.startswith('rtl/'):(d/n).write_bytes(b)
  actual=(qsys/MODULE/'synthesis'/(MODULE+'.v')).read_text();ports=declarations(actual,MODULE);require(len(ports)==meta['generated_ports'],'Qsys declaration count changed')
  stub=d/'stub.v';stub.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n')
  cpu=(rtl/'hack_cpu.sv').read_text();alias=d/'hack_cpu.sv';alias.write_text(swap_one(cpu,'hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),','wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  iv=iverilog.resolve();sub=qsys/MODULE/'synthesis/submodules';run=subprocess.run([str(iv/'bin/iverilog'),'-B',str(iv/'lib/x86_64-linux-gnu/ivl'),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',TOP,'-o',str(d/'test.vvp'),str(stub),str(sub/'atlas_ne2000_cdc_mailbox.sv'),*map(str,sorted(p for p in rtl.glob('*.sv') if p.name!='hack_cpu.sv')),str(alias)],text=True,capture_output=True,timeout=120)
  require(run.returncode==0,run.stderr);require(not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',run.stderr),run.stderr)
  require('FILE_DOCUMENT_READ_PIPELINE(1)' in new_top.decode(),'R3 not selected')
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(files.items()):z.writestr(NAME_R3+'/'+n,b)
 kit_data(out);return meta
def package(combined,rebuild,r2,qsys,iverilog,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 fit=fit_review(combined,rebuild).get('fit',{});require(fit.get('fit_success') and fit.get('integrity_ok') and fit.get('timing_reports_available'),'R2 evidence not complete')
 with tempfile.TemporaryDirectory() as td:
  m=Path(td)/'map.zip';summary=map_source(r2,qsys,iverilog,m);data=m.read_bytes()
 files={'source-map-r3.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R3).replace('original R2 kit','original R3 kit').encode(),'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R3').encode(),'run.sh':RUN.replace('R2','R3').replace('source-map-r2.zip','source-map-r3.zip').encode(),'START-HIER.txt':f'''ATLAS16 R3 – REGISTERGRENZE NUR FÜR GESCHÜTZTE DATEI-LESEZUGRIFFE\n\nAus diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nNeue geschützte MMIO-Datenregister; unveränderte Pins, Qsys und SDC.\nMap -> Retention-Gate -> Fitter -> TimeQuest.\nErgebnis im selben Ordner: {RESULT}\nKein FPGA-Anschluss, Assembler oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'corrupt R3 kit')
 print('PASS R3 exact-source structural candidate',summary,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('combined','rebuild','r2','qsys','iverilog','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.combined,a.rebuild,a.r2,a.qsys,a.iverilog,a.out)

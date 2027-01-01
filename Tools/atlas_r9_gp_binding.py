#!/usr/bin/env python3
"""Check actual GP-only generated Qsys delta; prepare separate top/QSF bindings."""
import argparse,base64,hashlib,json,re,tarfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from prepare_atlas_r9_gp import inspect_r8,patch_qsys,require,sha,once,QSYS,GEN,QSYS_INFO
GEN_PIN='da61f2ecef341d2e0f465319c065f2f2b49e1df979c6bf4f664c96f2317953ab'
TOP='rtl/atlas_file_document_continuity_board_top.sv'; QSF='atlas_document45_hid.qsf'
TOP_PIN='54b5ca4a98cc8f8efce0e0a0c438acef99369b5106097716ff2dba7d73e26f77'
QSF_PIN='b9fea0463caa92f9789b279808fbcd8f48d7d6030c935f5707e69114fa261bd8'
GP_FLAGS=(
 'qualified_key0_n','pixel_clock_ready','port_reset_active','client_hold','file_actual_cpu_reset','file_actual_service_reset','client_drained','guard_quiescent','guard_enabled','overlay_device_drained','overlay_host_drained','afsb_quiescent','afge_quiescent','file_adw_h_quiescent','file_adw_c_quiescent_host','file_document_quiescent','file_owner_enabled','file_management_access','file_native_owner_live','file_native_grant_active','file_load_active||file_verify_pending','host_read||host_write||overlay_device_read||overlay_device_write||file_afsb_read||file_afsb_write||file_afge_read||file_afge_write||file_admin_read||file_admin_write||file_adw_read||file_adw_write','protocol_fault||guard_config_rejected||overlay_host_protocol_fault||file_loader_fault||file_selector_fault||file_irq_fault||file_overlay_trap||file_document_code_fault||hdmi_failed')
def patch_shell(b):
 require(sha(b)==TOP_PIN,'wrong R8 top');anchor=b'    atlas_file_document_hps hps_sys(\n'; lines=['    wire [31:0] atlas_gp_in,atlas_gp_out;','    wire [22:0] gp_flags;']+[f'    assign gp_flags[{i}]={f};' for i,f in enumerate(GP_FLAGS)]+['    atlas_gp_witness gp_witness(.clk(system_clk),.hps_gpo(atlas_gp_out),.status_flags(gp_flags),.hps_gpi(atlas_gp_in));']
 return once(b,anchor,('\n'.join(lines)+'\n').encode()+anchor+b'        .hps_0_h2f_gp_gp_in(atlas_gp_in),.hps_0_h2f_gp_gp_out(atlas_gp_out),\n')
def patch_qsf(b):
 require(sha(b)==QSF_PIN,'wrong R8 QSF');return b+b'\n# R9 diagnostic-only GP crossing; no timing exception added here.\nset_global_assignment -name SYSTEMVERILOG_FILE rtl/atlas_gp_witness.sv\nset_instance_assignment -name SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS" -to atlas_gp_witness:gp_witness|req_meta\nset_instance_assignment -name SYNCHRONIZATION_REGISTER_CHAIN_LENGTH 2 -to atlas_gp_witness:gp_witness|req_meta\n'
def review_generated(rows,archive):
 require(archive.is_file() and not archive.is_symlink() and sha(archive.read_bytes())==GEN_PIN,'wrong generated evidence');new={}
 with tarfile.open(archive) as t:
  for m in t:
   p=PurePosixPath(m.name);require(not p.is_absolute() and '..' not in p.parts and (m.isdir() or m.isfile()),'unexpected member');
   if m.isfile():require(m.name not in new,'duplicate generated file');new[m.name]=t.extractfile(m).read()
 require(new[QSYS]==patch_qsys(rows[QSYS]),'Qsys source drift')
 a,b=(ET.fromstring(x[QSYS_INFO]) for x in (rows,new));aa,bb=([ET.tostring(v) for v in x.findall('connection')] for x in (a,b));require(len(aa)==304 and aa==bb,'changed generated interconnect')
 old={n:v for n,v in rows.items() if n.startswith(GEN+'synthesis/') or n==QSYS_INFO};require(set(old)<=set(new),'missing old generated artifact')
 changed={n for n,v in old.items() if new[n]!=v}
 # Exact two wrapper changes: only the new GP declaration and instance ports.
 for path,rx in ((GEN+'synthesis/atlas_file_document_hps.v',rb'^.*(?:hps_0_h2f_gp_gp_(?:in|out)).*\n'),(GEN+'synthesis/submodules/atlas_file_document_hps_hps_0.v',rb'^.*\bh2f_gp_(?:in|out)\b.*\n')):
  stripped,count=re.subn(rx,b'',new[path],flags=re.M);require(count==4 and stripped==old[path],'wrapper GP delta changed '+path)
 prim=GEN+'synthesis/submodules/atlas_file_document_hps_hps_0_fpga_interfaces.sv';v=new[prim];v,c=re.subn(rb'// h2f_gp\n ,input wire \[32 - 1 : 0 \] h2f_gp_in\n ,output wire \[32 - 1 : 0 \] h2f_gp_out\n',b'',v);require(c==1,'missing hard GP ports');v,c=re.subn(rb'cyclonev_hps_interface_mpu_general_purpose h2f_gp\(\n.*?\n\);\n\n\n',b'',v,flags=re.S);require(c==1 and v==old[prim],'hard GP primitive delta changed')
 sysid=GEN+'synthesis/submodules/atlas_file_document_hps_sysid_qsys.v';require(re.sub(rb'address \? \d+ :',b'address ? TIMESTAMP :',new[sysid])==re.sub(rb'address \? \d+ :',b'address ? TIMESTAMP :',old[sysid]),'sysid change other than timestamp')
 sdram=GEN+'synthesis/submodules/hps_sdram_p0_parameters.tcl';norm=lambda v:re.sub(rb'(?<=GLOBAL_hps_sdram_p0_uniphy_temp_ver_code )\d+',b'TIMESTAMP',v);require(norm(old[sdram])==norm(new[sdram]),'SDRAM settings changed')
 qip=GEN+'synthesis/atlas_file_document_hps.qip';def_params=lambda v:[(l.rsplit('"',2)[0],base64.b64decode(x[1]).decode().split()) for l in v.decode().splitlines() if 'IP_COMPONENT_PARAMETER' in l and (x:=l.rsplit('"',2)[1].split('::'))[0]=='aHBzX3BhcmFtZXRlcl9tYXA='];pa,pb=def_params(old[qip]),def_params(new[qip]);require(len(pa)==len(pb)==2,'HPS parameter map inventory')
 for (i,x),(j,y) in zip(pa,pb):require(i==j and len(x)==len(y) and [(k,p,q) for k,(p,q) in enumerate(zip(x,y)) if p!=q]==[(8203,'false','true')] and x[8202]=='GP_Enable','unexpected HPS parameter map change')
 allowed={QSYS_INFO,GEN+'synthesis/atlas_file_document_hps.debuginfo',qip,GEN+'synthesis/atlas_file_document_hps.v',GEN+'synthesis/atlas_file_document_hps_hps_0_hps.svd',GEN+'synthesis/submodules/atlas_file_document_hps_hps_0.v',prim,sysid,sdram};require(changed==allowed,'unexpected generated change list')
 return {'connections':len(aa),'old_leaf_unchanged':len(old)-len(changed),'changed_files':sorted(changed),'generated_evidence_sha256':GEN_PIN,'physical_access_allowed':False}
def stage(r8,generated,out):
 rows=inspect_r8(r8);review=review_generated(rows,generated);require(not out.exists(),'output exists');out.mkdir();
 payload={TOP:patch_shell(rows[TOP]),QSF:patch_qsf(rows[QSF]),'rtl/atlas_gp_witness.sv':(Path(__file__).resolve().parents[1]/'Hardware/atlas_gp_witness.sv').read_bytes()}
 for n,b in payload.items():p=out/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(b)
 review['input_qsf_sha256']=QSF_PIN;review['input_top_sha256']=TOP_PIN;review['outputs']={n:sha(b) for n,b in payload.items()};(out/'R9-BINDING.json').write_text(json.dumps(review,indent=2,sort_keys=True)+'\n');return review
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('generated',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(stage(a.r8,a.generated,a.out),indent=2))

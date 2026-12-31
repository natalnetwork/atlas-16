"""Distinct source-only AFSM v4 board shell; pin/Qsys stability and reset wiring."""
import argparse,hashlib,json,re,tempfile
from pathlib import Path
from prepare_file_document_lifetime_board import render as old_render,derive as old_derive,TOP as OLD,MODULE
from test_prepare_file_document_board import elaborate,declarations,require
from review_overlay_qsys_files import instances,one
from prepare_file_document_continuity_board import render,derive,TOP
ROOT=Path(__file__).resolve().parents[1]

def check(old,new,core):
 require(declarations(new,TOP)==declarations(old,OLD),'physical pin signature changed')
 actual={'FILE_ACTUAL_SERVICE_RESET':'file_actual_service_reset','FILE_ACTUAL_CPU_RESET':'file_actual_cpu_reset'}
 guard={'continuity_host_reset':'file_actual_service_reset||file_admin_reset||file_adw_reset',
        'continuity_cpu_reset':'file_actual_cpu_reset',
        'continuity_external_loss':'!KEY[0]||port_reset_active||!file_board_ready||overlay_host_protocol_fault',
        'continuity_bus_reset':'file_admin_reset'}
 for kind in ('atlas16_top','atlas_file_board_services','atlas_file_supervisor_mmio',MODULE):
  a=one(instances(old,kind),'old '+kind);b=one(instances(new,kind),'new '+kind)
  params={**a[1],'DOCUMENT_CONTINUITY':'1'} if kind=='atlas_file_supervisor_mmio' else a[1]
  extra=actual if kind=='atlas16_top' else guard if kind=='atlas_file_supervisor_mmio' else {}
  require(a[0]==b[0] and b[1]==params and b[2]=={**a[2],**extra},kind+' binding mismatch')
 for v in actual.values():
  require(new.count('    wire '+v+';')==1,'wrong reset witness width')
  require(len(re.findall(r'(?<!\.)\b'+v+r'\b',new))==3,'extra reset witness driver or use')
 require(new.count('assign services_reset=!file_board_ready||file_admin_reset||file_adw_reset;')==1,'legacy service reset changed')
 for n,actual_reset in [('FILE_ACTUAL_SERVICE_RESET','rst'),('FILE_ACTUAL_CPU_RESET','cpu_rst_combined')]:
  require(len(re.findall(r'\bassign\s+'+n+r'\s*=\s*'+actual_reset+r'\s*;',core))==1,'actual reset output source mismatch')
  require(len(re.findall(r'\b'+n+r'\b',core))==2,'unexpected actual reset output use')
 require('.h_clk(FILE_H_CLK),.cpu_clk(clk),.reset(rst),.cpu_rst(cpu_rst_combined),' in core,'actual document service reset inputs drifted')
 return one(instances(new,MODULE),'Qsys')[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);prior=d/'prior';dest=d/'current';old_derive(prior);derive(dest)
  old=old_render();src=(dest/(TOP+'.sv')).read_text();require(src==render(),'nondeterministic source');core=(ROOT/'Hardware/atlas16_top.sv').read_text();bind=check(old,src,core)
  qrel=MODULE+'.qsys';require((dest/qrel).read_bytes()==(prior/qrel).read_bytes(),'Qsys modified')
  ip=lambda p:{x.relative_to(p):x.read_bytes() for x in (p/'ip').rglob('*') if x.is_file()}
  require(ip(dest)==ip(prior),'IP source changed')
  manifest=json.loads((dest/'board_source.json').read_text());require(manifest['board_shell_sha256']==hashlib.sha256(src.encode()).hexdigest(),'shell hash mismatch')
  require(not any(manifest[k] for k in ('generated_review_complete','protected_driver_supplied','fit_allowed','physical_access_allowed')),'authority claimed')
  cases=[('.DOCUMENT_CONTINUITY(1)','.DOCUMENT_CONTINUITY(0)'),
         ('.continuity_host_reset(file_actual_service_reset||file_admin_reset||file_adw_reset)', '.continuity_host_reset(file_admin_reset)'),
         ('.continuity_cpu_reset(file_actual_cpu_reset)', '.continuity_cpu_reset(file_adw_reset)'),
         ('.continuity_bus_reset(file_admin_reset)', '.continuity_bus_reset(services_reset)'),
         ('.continuity_external_loss(!KEY[0]||port_reset_active||!file_board_ready||overlay_host_protocol_fault)', ".continuity_external_loss(1'b0)"),
         ('.FILE_ACTUAL_CPU_RESET(file_actual_cpu_reset)', '.FILE_ACTUAL_CPU_RESET()'),
         ('wire file_actual_service_reset;',"wire file_actual_service_reset; assign file_actual_service_reset=1'b0;")]
  for before,after in cases:
   require(before in src,'mutation anchor');mut=src.replace(before,after,1)
   try:check(old,mut,core)
   except (ValueError,AssertionError):pass
   else:raise AssertionError('accepted shell mutation '+before)
  for before,after in [('assign FILE_ACTUAL_CPU_RESET=cpu_rst_combined;', 'assign FILE_ACTUAL_CPU_RESET=rst;'),
                       ('assign FILE_ACTUAL_SERVICE_RESET=rst;', "assign FILE_ACTUAL_SERVICE_RESET=1'b0;")]:
   require(before in core,'core mutation anchor')
   try:check(old,src,core.replace(before,after,1))
   except (ValueError,AssertionError):pass
   else:raise AssertionError('accepted actual reset output mutation')
  elaborate(a.iverilog_root.resolve(),dest/(TOP+'.sv'),TOP,bind,d)
  print('PASS v4 source-only board/actual reset bindings, 9 defects rejected, unchanged Qsys and pins')
if __name__=='__main__':main()

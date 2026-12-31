"""Actual board RTL shell elaborated with synthetic named Qsys, no vendor IP."""
import argparse,json,re,tempfile,subprocess
from pathlib import Path
from test_hps_ddr_board import declarations
from review_overlay_qsys_files import instances,one,EXPORTED
from verify_hps_ddr_generated import CONTROL
from verify_extended_hps import PORTS
from review_file_qsys import WINDOWS,roles,invert
from prepare_file_board_shell import BASE
from prepare_file_admin_profile import render as old_shell,MODULE as OLD,TOP as OLD_TOP
from prepare_file_document_board import derive,render,MODULE,TOP,DRAINS,CORE,BUS
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def review(prior,new):
 require(declarations(new,TOP)==declarations(prior,OLD_TOP),'physical ports drift')
 for kind in ('atlas16_top','atlas_file_board_services','atlas_file_supervisor_mmio'):
  a=one(instances(prior,kind),'prior '+kind);b=one(instances(new,kind),'new '+kind)
  extra=CORE if kind=='atlas16_top' else ({**DRAINS,'document_code_policy':'file_document_code_policy'} if kind=='atlas_file_board_services' else DRAINS)
  profile='FILE_DOCUMENT_CANDIDATE' if kind=='atlas16_top' else 'DOCUMENT_PROFILE'
  require(a[0]==b[0] and b[1]=={**a[1],profile:'1'} and b[2]=={**a[2],**extra},kind+' binding mismatch')
 a=one(instances(prior,OLD),'prior Qsys');b=one(instances(new,MODULE),'new Qsys')
 require(a[0:2]==b[0:2] and b[2]=={**a[2],**BUS},'Qsys binding mismatch')
 require(new.count('assign services_reset=!file_board_ready||file_admin_reset||file_adw_reset;')==1,'reset missing')
 for name,width in {**{f'file_adw_{r}':w for r,(_,w) in roles(5).items()},**{n:1 for n in ('file_adw_reset','file_document_code_policy',*DRAINS.values())}}.items():
  require(new.count('    wire '+(f'[{width-1}:0] ' if width>1 else '')+name+';')==1,'wire width mismatch '+name)
 # only signals from actual hardware are permitted; check no other
 # assignment or instance mentions the authority output besides the bindings.
 for n in ('file_document_code_policy',*DRAINS.values()):
  expected=3 if n=='file_document_code_policy' else 4 # declaration plus all named instances
  require(len(re.findall(r'(?<!\.)\b'+n+r'\b',new))==expected,'unexpected writer of '+n)
 return b[2]
def elaborate(iv,source,top,bind,d):
 libs=iv/'lib/x86_64-linux-gnu/ivl'
 # Synthetic Qsys fixture based only on reviewed independent declarations.
 old=BASE.read_text();old_outer=declarations(old,'atlas_hps_ddr_board_top')
 base_bind=one(instances(old,'atlas_ddr_hps'),'original Qsys')[2]
 hard={n:(old_outer[v.split('[')[0].strip()][0],1 if '[' in v else old_outer[v.split('[')[0].strip()][1]) for n,v in base_bind.items() if n.startswith(('memory_','hps_0_hps_io_'))}
 baseports=dict(PORTS,**{'ddr_ctrl_'+k:v for k,v in CONTROL.items()},**hard)
 for n in ('hps_0_f2h_cold_reset_req_reset_n','hps_0_f2h_debug_reset_req_reset_n','hps_0_f2h_warm_reset_req_reset_n'):baseports[n]=('input',1)
 baseports.update({'hps_0_f2h_stm_hw_events_stm_hwevents':('input',28),'button_pio_external_connection_export':('input',2),'dipsw_pio_external_connection_export':('input',4),'led_pio_external_connection_export':('output',8)})
 ov={n:(di.lower(),w) for n,(di,w) in EXPORTED.items()}
 fw={f'file_{bus}_{role}':(di.lower(),w) for bus,(width,_,_) in WINDOWS.items() for role,(di,w) in invert(roles(width)).items()}
 for bus in ('admin','adw'):
  fw.update({f'file_{bus}_{r}':(di.lower(),w) for r,(di,w) in invert(roles(5)).items()});fw[f'file_{bus}_reset']=('output',1)
 ports=dict(baseports,**ov,**fw);require(set(ports)==set(bind),'fixture roles')
 q=d/'fixture.v';q.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n')
 sources=sorted(f for f in HW.glob('*.sv') if not f.name.startswith('tb_') and f.name!='hack_cpu.sv')
 # Icarus assertion on direct packed-member generated port; equivalent
 # simulation alias, original source remains unchanged.
 cpu=(HW/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),'
 require(cpu.count(old)==1,'Icarus alias anchor')
 alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
 cmd=[str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-I',str(HW),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',top,
      '-o',str(d/'candidate.vvp'),str(q),str(source),*map(str,sources),str(alias),str(HW/'video_selftest/atlas_diag_hdmi_init.sv'),str(HW/'experimental/atlas_reflected_file_crc.sv')]
 r=subprocess.run(cmd,capture_output=True,text=True);require(r.returncode==0,r.stderr)
 require(not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',r.stderr),r.stderr)
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);dest=d/'new';derive(dest)
  prior=old_shell();src=(dest/(TOP+'.sv')).read_text();require(src==render(),'nondeterministic source');bind=review(prior,src)
  manifest=json.loads((dest/'board_source.json').read_text());require(not any(manifest[k] for k in ('generated_review_complete','protected_driver_supplied','fit_allowed','physical_access_allowed')),'authority claimed')
  require(not list(dest.glob('*.qpf')) and not list(dest.glob('*.qsf')) and not list(dest.glob('*.sof')),'unexpected build project')
  # source review checks exact binding; independently challenge it
  cases=[('.FILE_DOCUMENT_CANDIDATE(1)','.FILE_DOCUMENT_CANDIDATE(0)'),('.FILE_DOC_CODE_PROTECTED(file_document_code_policy)',".FILE_DOC_CODE_PROTECTED(1'b1)"),
         ('.FILE_ADW_H_ACCESS(file_management_access)',".FILE_ADW_H_ACCESS(1'b1)"),('||file_adw_reset',''),
         ('.FILE_ADW_C_QUIESCENT_HOST(file_adw_c_quiescent_host)','.FILE_ADW_C_QUIESCENT_HOST(file_adw_h_quiescent)'),
         ('.file_adw_address(file_adw_address)','.file_adw_address(file_admin_address)'),
         ('wire [4:0] file_adw_address;','wire [3:0] file_adw_address;'),
         ('.document_code_fault(file_document_code_fault)',".document_code_fault(1'b0)"),
         ('.document_code_policy(file_document_code_policy)',".document_code_policy()"),
         ('.DOCUMENT_PROFILE(1)','.DOCUMENT_PROFILE(0)')]
  for i,(before,after) in enumerate(cases):
   require(before in src,'mutation anchor');mut=src.replace(before,after,1)
   try:review(prior,mut)
   except (ValueError,AssertionError):pass
   else:raise AssertionError(f'accepted mutation {i}')
  elaborate(iv,dest/(TOP+'.sv'),TOP,bind,d)
  try:derive(dest)
  except FileExistsError:pass
  else:raise AssertionError('overwrites existing output')
  print(f'PASS actual document board shell with synthetic Qsys; {len(cases)} binding mutations rejected; no pin changes')
if __name__=='__main__':main()

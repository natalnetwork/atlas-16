"""Compiling fault mutations for the service-owned three-port drain and WNS1."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SERVICE=ROOT/'Software/tools/atlas_file_hps_service.c'
SUP=ROOT/'Software/tools/atlas_file_supervisor.c'
RTL=ROOT/'Hardware/atlas_file_hps_bulk_bridge.sv'
CASES=[
 ('finish-clears-before-third-drain',SUP,'ATLAS_HPS_SUP_SOURCE','if(!drain(s))return fence(s);\n    if(s->finish_gate&&s->finish_gate(s->finish_context)!=1)return fence(s);','if(!drain(s))return fence(s);'),
 ('ignore-cpu-drain',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','return v->host_drained&&v->cpu_drained&&v->withdrawn;','return v->host_drained&&v->withdrawn;'),
 ('ignore-host-drain',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','return v->host_drained&&v->cpu_drained&&v->withdrawn;','return v->cpu_drained&&v->withdrawn;'),
 ('ignore-withdrawal',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','return v->host_drained&&v->cpu_drained&&v->withdrawn;','return v->host_drained&&v->cpu_drained;'),
 ('ignore-afsb-feature',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','s->afsb.raw.read32(s->afsb.raw.context,30,&feature)||feature!=UINT32_C(0x31534e57)||','((void)s->afsb.raw.read32(s->afsb.raw.context,30,&feature), false)||'),
 ('ignore-adw-cap',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','s->adw_io.read32(s->adw_io.context,0,&cw)||cw!=UINT32_C(0x31574441)||','((void)s->adw_io.read32(s->adw_io.context,0,&cw), false)||'),
 ('ignore-adw-live',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','||(sw&~UINT32_C(16)))return 0;','||(sw&~UINT32_C(48)))return 0;'),
 ('reset-reassertion',SERVICE,'ATLAS_HPS_SERVICE_SOURCE','(s->adw_seen_nonfresh&&o.fresh_reset)','(0&&s->adw_seen_nonfresh&&o.fresh_reset)'),
 ('snapshot-partial-response',RTL,'ATLAS_BULK_SOURCE','cap_count==141&&rsp_count==0&&cap_return[1]&&!stop_effective','cap_count==141&&cap_return[1]&&!stop_effective'),
 ('snapshot-tagged',RTL,'ATLAS_BULK_SOURCE','stage_boot==0&&stage_lease==0&&stage_owner==0&&stage_id==0&&','stage_id==0&&'),
 ('default-exposes-feature',RTL,'ATLAS_BULK_SOURCE',"30:if(h_access&&WITNESS_SNAP)avs_readdata=32'h31534e57;","30:if(h_access)avs_readdata=32'h31534e57;"),
]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,src,key,old,new in CASES:
   s=src.read_text();assert s.count(old)==1,(name,s.count(old))
   dst=Path(td)/(name+src.suffix);dst.write_text(s.replace(old,new,1))
   test='test_atlas_file_hps_witness_snap.py' if src==RTL else 'test_atlas_file_hps_adw1_service.py'
   r=subprocess.run([sys.executable,str(ROOT/'Tools'/test),'--iverilog-root',str(a.iverilog_root.resolve())],env=dict(os.environ,**{key:str(dst)}),text=True,capture_output=True,timeout=120)
   assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout[-700:],r.stderr[-1800:])
   print('PASS compiling mutant rejected',name,flush=True)
if __name__=='__main__':main()

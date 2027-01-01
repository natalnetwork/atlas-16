"""Strict enum equality for the three bounded first-configuration phase waits."""
import argparse,json
from pathlib import Path
from prepare_atlas_protected_kernel import require,sha,regular
from patch_atlas_target_bridge_readback import once
from patch_atlas_manager_readback import SOURCE
PIN='95dffc0849c7486cb608e1a3afb60c6694b88bf4c65ce9f21344eb73cf7677e3'
OLD='if ((socfpga_fpga_state_get(priv) & state) != 0)';NEW='if (socfpga_fpga_state_get(priv) == state)'
def patch_text(s):return once(s,OLD,NEW)
def patch(src):
 src=src.resolve(strict=True);mf=regular(src/'atlas16-source-manifest.json');m=json.loads(mf.read_text());f=regular(src/SOURCE)
 require(m.get('manager_readback') and m.get('physical_access_allowed') is False and not m.get('first_config_state_wait'),'manager stage required')
 require(sha(f)==PIN and m['manager_readback']['patched_sha256']==PIN,'unexpected manager driver source')
 old=f.read_text();new=patch_text(old);require(once(new,NEW,OLD)==old,'non-state source changed');f.write_text(new)
 m['first_config_state_wait']={'source_pin':PIN,'patched_sha256':sha(f),'physical_access_allowed':False};m['manager_readback']['patched_sha256']=sha(f);m['bridge_patch']['patched_files'][SOURCE]=sha(f);mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m['first_config_state_wait']
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(patch(a.source),indent=2))

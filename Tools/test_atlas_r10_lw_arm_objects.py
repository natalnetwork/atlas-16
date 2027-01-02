#!/usr/bin/env python3
"""Compile experimental R10 objects using exact R9 target compiler/config.
No stage mutation, link, boot image or physical access."""
import argparse,hashlib,json,os,re,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PIN_CONFIG='ad68ea43a7cec0dc684845e3c7707f842ae4801a45b6fac29fc39c7901ec1b8e'
PIN_CC='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build',type=Path);p.add_argument('cross',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    build=a.build.resolve();cross=a.cross.resolve();dst=a.out.resolve()
    assert sha(build/'.config')==PIN_CONFIG and sha(cross/'usr/bin/arm-linux-gnueabihf-gcc-14')==PIN_CC
    assert not dst.exists();dst.mkdir()
    cmd=(build/'drivers/fpga/atlas16/.atlas_hps_gp_observer_kernel.o.cmd').read_text().splitlines()[0].split(' := ',1)[1]
    args=shlex.split(cmd);assert args[0]=='arm-linux-gnueabihf-gcc-14' and args[-4:-2]==['-c','-o'] and args[-1].endswith('atlas_hps_gp_observer_kernel.c')
    assert not any(x in args for x in (';','&&','||','|','>','<'))
    # Reuse the audited kernel CFLAGS, not the source or output from .cmd.
    flags=[x for x in args[1:-4] if not x.startswith('-Wp,-MMD,') and not x.startswith('-DKBUILD_BASENAME=')]
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/driver'
    files=['experimental/atlas_hps_gp_epoch.c','experimental/atlas_hps_lw_diag.c','experimental/atlas_hps_lw_diag_kernel.c','atlas_hps_bridge_owner.c','atlas_hps_socfpga_image.c']
    hashes={}
    for n in files:
        src=base/n;obj=dst/(src.stem+'.o')
        subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-I'+str(base),'-I'+str(base/'experimental'),*flags,'-DCONFIG_ATLAS16_R10_LW_CONTROL_DIAG=1','-DKBUILD_BASENAME="'+src.stem+'"','-c','-o',str(obj),str(src)],cwd=build,env=env,check=True)
        h=subprocess.check_output(['readelf','-h',str(obj)],text=True);assert 'ELF32' in h and re.search(r'Machine:\s+ARM',h)
        hashes[obj.name]=sha(obj);print('ARM object',obj.name,hashes[obj.name])
    obj=dst/'atlas_hps_lw_diag_kernel.o'
    sym=subprocess.check_output(['readelf','-Ws',str(obj)],text=True)
    und={l.split()[-1] for l in sym.splitlines() if re.search(r'\bUND\s+\S+',l)}
    assert {'fpga_bridge_enable','fpga_bridge_disable','atlas_lw_diag_once','atlas_socfpga_fence','atlas_target_gp_read_gpi','atlas_target_gp_read_gpo','atlas_target_gp_write_gpo','of_find_node_opts_by_path','of_device_is_available','of_property_read_string'}<=und,und
    assert not any(re.search('ioremap|readl|writel|atlas_kio_chrdev_register|atlas_bridge_owner_step_r8|fpga_mgr_load',s) for s in und)
    dis=subprocess.check_output([str(cross/'usr/bin/arm-linux-gnueabihf-objdump'),'-dr','--disassemble=effect',str(obj)],env=env,text=True)
    assert len(re.findall(r'R_ARM_CALL\s+fpga_bridge_enable',dis))==1 and len(re.findall(r'R_ARM_CALL\s+fpga_bridge_disable',dis))==1
    # Both effects load the first bridge pointer (zero offset), not an
    # arbitrary index. Disassembly retained for audit, not run.
    for name in ('enable','disable'):
        assert re.search(r'ldr\s+r0, \[r\d+\]\n[^\n]*bl[^\n]*fpga_bridge_'+name,dis),dis
    # Default (no candidate opt-in) must compile only the inert stub.
    src=base/'experimental/atlas_hps_lw_diag_kernel.c';stub=dst/'atlas_hps_lw_diag_kernel-inert.o'
    subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-I'+str(base),'-I'+str(base/'experimental'),*flags,'-DKBUILD_BASENAME="atlas_hps_lw_diag_kernel"','-c','-o',str(stub),str(src)],cwd=build,env=env,check=True)
    ss=subprocess.check_output(['readelf','-Ws',str(stub)],text=True)
    assert 'atlas_lw_diag_kernel_once' in ss and not any(s in ss for s in ('fpga_bridge_enable','fpga_bridge_disable','atlas_target_gp_write_gpo','atlas_lw_diag_once'))
    hashes[stub.name]=sha(stub)
    print('PASS default adapter remains inert',hashes[stub.name])
    (dst/'effect.disassembly.txt').write_text(dis)
    (dst/'report.json').write_text(json.dumps({'object_sha256':hashes,'config_sha256':PIN_CONFIG,'one_lw_enable_and_disable_reference_only':True,'physical_access_allowed':False,'target_linked':False,'provider_qualified':False},indent=2,sort_keys=True)+'\n')
    print('PASS source-only ARM objects, explicit single LW bridge reference each, no aperture/provider operations')
if __name__=='__main__':main()

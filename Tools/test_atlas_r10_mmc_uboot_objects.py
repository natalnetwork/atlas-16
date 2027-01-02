#!/usr/bin/env python3
"""Compile unlinked final MMC policy and U-Boot adapter with exact R9 flags."""
import argparse,hashlib,json,os,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('build','cross','output'):p.add_argument(name,type=Path)
    a=p.parse_args();build,cross,out=(getattr(a,k).resolve() for k in ('build','cross','output'))
    assert not out.exists()
    assert sha(build/'.config')=='3e1a32c7e9e05d088597c5aefae21d2c404ddc6d7b2fe25974bcf265ade4408f'
    path=build/'common/.main.o.cmd';assert sha(path)=='31614aeaa14c268bad23831f672426bce9d0cb4169702db058b1cb7c4f0ad0c7'
    cmd=shlex.split(path.read_text().splitlines()[0].split(' := ',1)[1])
    assert cmd[0]=='arm-linux-gnueabihf-gcc-14' and cmd[-4:-2]==['-c','-o'] and cmd[-1].endswith('/common/main.c')
    compiler=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
    assert sha(compiler)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/driver/experimental';out.mkdir();result={}
    files=[ROOT/'Software/boot/atlas_r10_mmc_uboot.c',base/'atlas_r10_master_idle.c',base/'atlas_r10_mmc_quiesce.c', ROOT/'Software/boot/atlas_r10_final_uboot.c',base/'atlas_r10_final_reset.c']
    for f in files:
        obj=out/(f.stem+'.o')
        args=[str(compiler),*(x for x in cmd[1:-4] if not x.startswith('-Wp,-MD,')),'-I'+str(base),'-c','-o',str(obj),str(f)]
        subprocess.run(args,cwd=build,env=env,check=True,timeout=60)
        nm=subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-nm'),'-u',str(obj)],env=env,check=True,capture_output=True,text=True).stdout
        if f.stem=='atlas_r10_mmc_uboot':
            assert 'atlas_r10_mmc_quiesce' in nm,nm
            objdump=cross/'usr/bin/arm-linux-gnueabihf-objdump'
            def dis(sym):
                return subprocess.run([str(objdump),'-dr','--disassemble='+sym,str(obj)],env=env,check=True,capture_output=True,text=True).stdout
            obs=dis('observe');clear=dis('clear_enable')
            assert all(x in obs for x in ('0x4000','0xff70','#72','#140','#44','#128')) and obs.count('dmb')==5,obs
            assert all(x in clear for x in ('0x4000','0xff70','0x4080','0x2000000','#128','bic.w')) and clear.count('dmb')==2,clear
            assert sum('\tstr' in ln and '[ip]' in ln for ln in clear.splitlines())==1,clear
            (out/'observe.disasm').write_text(obs);(out/'clear-enable.disasm').write_text(clear)
        if f.stem=='atlas_r10_final_uboot':
            assert 'atlas_r10_mmc_uboot_quiesce' in nm and 'atlas_r10_final_reset' in nm,nm
            resetdis=subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-objdump'),'-dr','--disassemble=reset_effect',str(obj)],env=env,check=True,capture_output=True,text=True).stdout
            assert all(x in resetdis for x in ('0x400000','0xffd0','0xffc2','#20','#24','#28','#128','#255')) and resetdis.count('dmb')==5,resetdis
            assert sum('\tstr.w\t' in ln and '[ip, #20]' in ln for ln in resetdis.splitlines())==1,resetdis
            (out/'final-reset-effect.disasm').write_text(resetdis)
        assert not any(s in nm for s in ('reset_cpu','socfpga_per_reset','fs_read','mmc_send_cmd','fpga_bridge','ioremap'))
        result[f.stem]={'sha256':sha(obj),'undefined_symbols':nm.splitlines()};print('PASS ARM object',f.stem,sha(obj))
    (out/'objects.json').write_text(json.dumps({'objects':result,'linked':False,'physical_access_allowed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()

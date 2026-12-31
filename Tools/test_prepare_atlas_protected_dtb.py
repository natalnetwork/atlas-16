"""Mutate copies of actual compiled candidate DTB; never boot or program."""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,verify,BRIDGES,WIN,OWNER,MANAGER
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dtb_directory',type=Path)
    p.add_argument('--fdtget',required=True);p.add_argument('--fdtput',required=True)
    a=p.parse_args();base=fdt_tree(a.dtb_directory/'baseline.dtb',a.fdtget);candidate=a.dtb_directory/'candidate.dtb'
    r=verify(base,fdt_tree(candidate,a.fdtget));assert r['physical_access_allowed'] is False
    cases={
        'missing-f2s': ['-t','s',BRIDGES['fpga2sdram'],'status','disabled'],
        'auto-enable': ['-t','x',BRIDGES['fpga2sdram'],'bridge-enable','1'],
        'auto-disable': ['-t','x',BRIDGES['lwhps2fpga'],'bridge-enable','0'],
        'lost-no-map': ['-d',WIN,'no-map'],
        'reserve-size': ['-t','x',WIN,'reg','30000000','4000000'],
        'reserve-base': ['-t','x',WIN,'reg','28000000','8000000'],
        'owner-enabled': ['-t','s',OWNER,'status','okay'],
        'owner-wrong-region': ['-t','x',OWNER,'memory-region','101'],
        'region-enable': ['-t','s','/soc/base_fpga_region','status','okay'],
        'mister-framebuffer': ['-t','s','/MiSTer_fb','status','okay'],
        'spi-alt': ['-t','s','/soc/spi@fff01000','status','okay'],
        'manager-disabled': ['-t','s',MANAGER,'status','disabled'],
        'marker-missing': ['-d','/chosen','atlas16,protected-candidate'],
        'unexpected-geometry': ['-t','x','/memory','reg','0','20000000'],
    }
    with tempfile.TemporaryDirectory() as td:
        for i,(name,cmd) in enumerate(cases.items()):
            v=Path(td)/f'{i}.dtb';shutil.copyfile(candidate,v)
            # fdtput options precede the file.
            k=2 if cmd[0]=='-t' else 1
            subprocess.run([a.fdtput,*cmd[:k],str(v),*cmd[k:]],check=True)
            try:verify(base,fdt_tree(v,a.fdtget))
            except ValueError:pass
            else:raise AssertionError('unsafe/mutated target accepted: '+name)
    print('PASS actual compiled DTB exact delta and',len(cases),'altered DTBs rejected; no physical access')
if __name__=='__main__':main()

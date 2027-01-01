#!/usr/bin/env python3
"""Build file-only isolated Linux-boot diagnostic, never flash or run it."""
import argparse,json,re,subprocess
from pathlib import Path
from prepare_atlas_isolated_uboot import prepare,validate,DISABLE,PATCHED,MAIN,DEFCONFIG,HEADER,replace_once
from build_atlas_isolated_uboot_candidate import environment,capture
from atlas_document45_r8_qts import review_qts,normalize,read_qts,sha,require
ROOT=Path(__file__).resolve().parents[1]
KERNEL_SHA='9d00672663c4b83caebdb67d6fe155258cb6bac578fc19be22f6c93e8e8307c2'
DTB_SHA='42d81b1cd74482d2c9a7f44e3009346ea3348c00c30b8006d3c997b271c78209'
CMDLINE='console=ttyS0,115200n8 rdinit=/init panic=0'
def pin(path,size,h):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==size and sha(path.read_bytes())==h,'wrong pinned boot artifact')
def stage(archive,generated,kernel,dtb,source):
    pin(kernel,7177968,KERNEL_SHA);pin(dtb,20766,DTB_SHA)
    require(0x8000+16560892<0x02000000<0x02000000+7177968<0x03f00000<0x03f00000+20766<0x04000000,'load ranges overlap')
    prepare(archive,source);qts=source/'board/terasic/de10-nano/qts'
    new=read_qts(generated);meta=review_qts(read_qts(qts),new)
    for n,b in new.items():(qts/n).write_bytes(normalize(b))
    require(validate(source) and {n:sha((qts/n).read_bytes()) for n in new}==meta['normalized_qts_sha256'],'isolation base invalid')
    original={p:sha((source/p).read_bytes()) for p in PATCHED}
    boot=ROOT/'Software/boot'
    for n in ('atlas_isolated_boot_gate.h','atlas_isolated_boot_gate.c'):
        p=source/'common'/n;require(not p.exists(),'unexpected old boot gate');p.write_bytes((boot/n).read_bytes())
    (source/MAIN).write_bytes((boot/'atlas_isolated_boot_uboot.c').read_bytes())
    mk=source/'common/Makefile'
    mk.write_text(replace_once(mk.read_text(),'obj-y += main.o\n','obj-y += main.o atlas_isolated_boot_gate.o\n'))
    cfg=source/DEFCONFIG;s=cfg.read_text()
    require('CONFIG_SHA256=y' not in s,'unexpected SHA config')
    s=s.replace('# CONFIG_SHA256 is not set\n','');cfg.write_text(s+'\nCONFIG_SHA256=y\n')
    h=source/HEADER;s=h.read_text()
    s,n=re.subn(r'^#define CONFIG_BOOTARGS[^\n]*',f'#define CONFIG_BOOTARGS\t"{CMDLINE}"',s,flags=re.M)
    require(n==1,'bootargs anchor mismatch');h.write_text(s)
    require(all(sha((source/k).read_bytes())==v for k,v in original.items() if k not in (MAIN,DEFCONFIG,HEADER)),'changed isolation policy')
    r=dict(status='pinned_isolated_boot_source_only',kernel_sha256=KERNEL_SHA,dtb_sha256=DTB_SHA,boot_allowed=False,physical_access_allowed=False,qts=meta,
           source_sha256={p:sha((source/p).read_bytes()) for p in (*PATCHED,'common/Makefile','common/atlas_isolated_boot_gate.c','common/atlas_isolated_boot_gate.h')})
    (source/'atlas-pinned-boot-source.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');return r
def verify(source,build,arm_root,*,kernel_sha=KERNEL_SHA):
    r=json.loads((source/'atlas-pinned-boot-source.json').read_text())
    require(r['kernel_sha256']==kernel_sha and r['dtb_sha256']==DTB_SHA,'unexpected image pin in source profile')
    require(all(sha((source/n).read_bytes())==h for n,h in r['source_sha256'].items()),'source drift')
    cfg=(build/'.config').read_text();pre=(build/'u-boot.cfg').read_text()
    for n in DISABLE:require(f'# CONFIG_{n} is not set' in cfg and f'#define CONFIG_{n} ' not in pre,'unsafe resolved command '+n)
    require('CONFIG_SHA256=y' in cfg and '#define CONFIG_ENV_IS_NOWHERE ' in pre and '#define CONFIG_ENV_IS_IN_MMC ' not in pre and f'#define CONFIG_BOOTARGS "{CMDLINE}"' in pre,'wrong compiled environment/hash')
    e=environment(arm_root);prefix='arm-linux-gnueabihf-';outputs={}
    for rel in ('u-boot','spl/u-boot-spl'):
        p=build/rel;elf=capture([prefix+'readelf','-h',str(p)],e)
        require(re.search(r'Class:\s+ELF32',elf) and 'Version5 EABI, soft-float ABI' in elf,'wrong ARM ABI')
        nm=capture([prefix+'nm',str(p)],e);names={l.split()[-1] for l in nm.splitlines() if l.split()}
        require('socfpga_bridges_reset' in names,'compiled reset absent')
        def dis(n):return capture([prefix+'objdump','-d','--disassemble='+n,str(p)],e)
        d=dis('socfpga_bridges_reset')
        require(re.search(r'\borr\.w\s+r\d+,\s*r\d+,\s*#7\b',d) and '<hang>' in d and 'fpgamgr_test_fpga_ready' not in d,'changed compiled reset path')
        if rel=='u-boot':
            require({'atlas_isolated_boot','atlas_isolated_images','atlas_observe','atlas_size','atlas_read','atlas_digest','atlas_launch','main_loop','do_bootz'}<=names,'pinned path not linked')
            require(not any(re.match(r'^(do_(bridge|fpga|mem|go|env_import|env_export|saveenv|source|load[bs]|unzip)|cli_loop|autoboot_command)',n) for n in names),'forbidden shell or device command linked')
            expected={'main_loop':('atlas_isolated_boot','hang'),'atlas_launch':('do_bootz',),'atlas_read':('fs_set_blk_dev','fs_read'),'atlas_size':('fs_set_blk_dev','fs_size'),'atlas_digest':('sha256_csum_wd',)}
            for n,calls in expected.items():require(all('<'+x+'>' in dis(n) for x in calls),'missing compiled call '+n)
            for h in (kernel_sha,DTB_SHA):require(p.read_bytes().count(bytes.fromhex(h))==1,'pinned image hash not exactly once in linked ELF')
            for text in (b'ATLAS16/ISOLINUX.BIN\0',b'ATLAS16/ISOLINUX.DTB\0'):require(text in p.read_bytes(),'fixed boot name absent')
        else:
            require({'board_init_f','sdram_mmr_init_full'}<=names,'missing SPL SDRAM path')
            d=dis('sdram_mmr_init_full')
            require('0x1ff' in d and 'fpgamgr_test_fpga_ready' not in d,'wrong SPL port isolation')
        outputs[rel]=dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
    p=build/'u-boot-with-spl.sfp';outputs[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()),do_not_flash=True)
    return dict(r,status='pinned_isolated_boot_linked_not_physically_qualified',outputs=outputs,resolved_config_sha256=sha((build/'.config').read_bytes()))
def build(archive,generated,kernel,dtb,output,arm_root,host_root):
    output=output.absolute();require(not output.exists() and not output.is_symlink(),'refuse overwrite');output.mkdir()
    source=output/'source';dest=output/'build';stage(archive,generated,kernel,dtb,source)
    e=environment(arm_root,host_root);e['SOURCE_DATE_EPOCH']='1798675200'
    settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
    with (output/'configure.log').open('w') as log:subprocess.run(['make',f'O={dest}',*settings,'Atlas16_isolation_defconfig'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
    with (output/'build.log').open('w') as log:subprocess.run(['make',f'O={dest}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
    result=verify(source,dest,arm_root);(output/'build-evidence.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('archive','generated','kernel','dtb','output','arm_root','host_root'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(build(*vars(a).values()),indent=2,sort_keys=True))

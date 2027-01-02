#!/usr/bin/env python3
"""Stage R10 isolated preflight U-Boot against exact newly built pins."""
import argparse,hashlib,json,re,shutil,struct
from pathlib import Path
from prepare_atlas_r10_spl_isolation import SOURCE_PINS,CONFIG_PIN
ROOT=Path(__file__).resolve().parents[1]
EXACT={**SOURCE_PINS,
 'common/main.c':'eabd32f47d6c0deebb752d3df6f51dae0458da25db6903e97d22adf62042671c',
 'common/atlas_isolated_boot_gate.c':'67047399a605b5a70e4f264a1569a92e4535fb362ab8159510e902bb7921effb',
 'common/atlas_isolated_boot_gate.h':'c4206be21d614c80877162fcdec7bba14f861de6ff8853b74c38ad293a1e5405',
 'common/Makefile':'3f15b6bc77fa8a7721a8e741806331eceb437e6cdd4c932146e5b9ef6e47fb3f',
 'configs/Atlas16_isolation_defconfig':'b6c16b053ff6e199a453ab94e101b7b6e253b5c4d95b7d64a1502aefa7944a61',
 'cmd/bootz.c':'dce31ad2b790b02c7a303258770cf46e38fedd49ed875cbff0774b394ce8720c',
 'common/bootm.c':'30f66c0b66d1c2e888b22aadd3de96a7b87e6e7eca99ee6dd180e75ec51bd2c1'}
DTB='4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2'
RBF='49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d'
CPIO='7c2c6af6198f2a252a484c698851a2fc516353c2067c9d87898132b1340ce64e'
EARLY={'spl.c':'32e373e889016a6a191b01da25895a56ea7187af2690f2cbb5399f5f68fed60d',
       'reset_manager.c':'cc831410414f7e153d50f889ed673d059cfee0c81ebe5b52861a002060542579'}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def replace(s,old,new):
    require(s.count(old)==1,'unexpected source anchor');return s.replace(old,new,1)
def plan(src,early,kernel,build_record,dtb):
    for name,h in EXACT.items():
        require((src/name).is_file() and sha((src/name).read_bytes())==h,'R9 source drift '+name)
    e=json.loads((early/'R10-SPL-ISOLATION.json').read_text())
    require(e.get('source_pins')==SOURCE_PINS and e.get('config_sha256')==CONFIG_PIN and e.get('outputs')==EARLY and e.get('physical_access_allowed') is False,'early source pin invalid')
    for name,h in EARLY.items():require(sha((early/name).read_bytes())==h,'early source drift')
    r=json.loads(build_record.read_text())
    require(r.get('profile')=='R10-RESET-PREFLIGHT' and r.get('rbf_sha256')==RBF and r.get('initramfs_sha256')==CPIO and all(r.get(n) is False for n in ('lw_effect_caller_present','physical_access_allowed','boot_qualified')),'not isolated preflight kernel record')
    require(kernel.is_file() and not kernel.is_symlink() and 0<kernel.stat().st_size<=16*1024*1024,'kernel size')
    k=kernel.read_bytes();d=dtb.read_bytes()
    require(len(k)==r.get('zimage_size') and sha(k)==r.get('zimage_sha256') and k[0x24:0x28]==bytes.fromhex('18286f01'),'kernel pin')
    require(sha(d)==DTB and len(d)<65536 and d[:4]==bytes.fromhex('d00dfeed') and struct.unpack_from('>I',d,4)[0]==len(d),'restricted DTB pin')
    files={'arch/arm/mach-socfpga/'+name:(early/name).read_bytes() for name in EARLY}
    gate=(src/'common/atlas_isolated_boot_gate.c').read_text()
    def image(name,addr,raw):return '    {"ATLAS16/'+name+'",'+addr+'UL,'+str(len(raw))+'UL,{'+','.join('0x'+sha(raw)[i:i+2] for i in range(0,64,2))+'}},'
    for name,addr,raw in (('ISOLINUX.BIN','0x02000000',k),('ISOLINUX.DTB','0x03f00000',d)):
        old=re.findall(r'^    \{"ATLAS16/'+re.escape(name)+r'".*$',gate,re.M);require(len(old)==1,'missing pin row')
        gate=replace(gate,old[0],image(name,addr,raw))
    files['common/atlas_isolated_boot_gate.c']=gate.encode()
    main=(src/'common/main.c').read_text()
    main=replace(main,'DECLARE_GLOBAL_DATA_PTR;','DECLARE_GLOBAL_DATA_PTR;\nextern int atlas_r10_uboot_prepare_launch(int,int);')
    main=replace(main,'len>8684424UL','len>'+str(max(len(k),len(d)))+'UL')
    main=replace(main,'    puts("Atlas16: pinned isolated Linux and disabled-provider DTB verified; no FPGA load\\n");',
      '''    /* This static callback is reached only after both exact files
     * were size/hash checked and all media reads and the final isolation
     * observation ended. bootz receives RAM addresses, no initrd file. */
    if(atlas_r10_uboot_prepare_launch(1,1)||atlas_observe(context))return -1;
    puts("Atlas16 R10: pinned Linux/DTB verified; SDMMC isolated; no FPGA load\\n");''')
    main=replace(main,'Atlas16 R8 pinned isolation diagnostic; no command shell','Atlas16 R10 isolated reset preflight; no command shell')
    files['common/main.c']=main.encode()
    mk=(src/'common/Makefile').read_text()
    files['common/Makefile']=replace(mk,'obj-y += main.o atlas_isolated_boot_gate.o','''obj-y += main.o atlas_isolated_boot_gate.o
obj-y += atlas_r10_master_idle.o atlas_r10_mmc_quiesce.o atlas_r10_mmc_uboot.o
obj-y += atlas_r10_final_reset.o atlas_r10_final_uboot.o''').encode()
    for n in ('atlas_r10_master_idle.c','atlas_r10_master_idle.h','atlas_r10_mmc_quiesce.c','atlas_r10_mmc_quiesce.h','atlas_r10_final_reset.c','atlas_r10_final_reset.h'):
        files['common/'+n]=(ROOT/'Software/driver/experimental'/n).read_bytes()
    for n in ('atlas_r10_mmc_uboot.c','atlas_r10_final_uboot.c'):
        files['common/'+n]=(ROOT/'Software/boot'/n).read_bytes()
    m={'profile':'R10-ISOLATED-RESET-PREFLIGHT','base_pins':EXACT,'config_sha256':CONFIG_PIN,
       'kernel_sha256':sha(k),'kernel_size':len(k),'dtb_sha256':sha(d),'dtb_size':len(d),
       'kernel_build_record_sha256':sha(build_record.read_bytes()),'outputs':{n:sha(data) for n,data in files.items()},
       'physical_access_allowed':False,'fpga_bridge_release_allowed':False,'boot_qualified':False}
    return files,m
def stage(src,early,kernel,record,dtb,dst):
    require(not dst.exists() and not dst.is_symlink(),'fresh clone required')
    files,m=plan(src,early,kernel,record,dtb)
    shutil.copytree(src,dst,symlinks=True)
    for n,h in EXACT.items():require(sha((dst/n).read_bytes())==h,'clone mismatch')
    for n,data in files.items():(dst/n).write_bytes(data)
    (dst/'atlas-r10-boot-stage.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
    return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','early_stage','kernel','build_record','dtb','output'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))

#!/usr/bin/env python3
"""Re-pin only the physically proven R5 isolated boot source for the observer.
No device access, FPGA programming, or bridge release. R5 stays unchanged.
"""
import argparse,hashlib,json,re,shutil,struct
from pathlib import Path
from build_atlas_document45_r8_pinned_boot import KERNEL_SHA,DTB_SHA,pin
from prepare_atlas_isolated_uboot import replace_once
from review_atlas_uboot_source import require
R5_MANIFEST='1c5d26ea92757e7e2bcfc2ae716adae8eaa2b3472b0f5906c2f3a2ffbf42eb41'
GATE='common/atlas_isolated_boot_gate.c';MAIN='common/main.c'
GATE_PIN='c79cf58b23388d1241949b002275e19dac401aebb76615873c1f1629702773fc'
MAIN_PIN='bd2e23317dd49277a6cd4023122165b1aca9e840baf1eefcc51e77eeeda057f2'
def sha(b):return hashlib.sha256(b).hexdigest()
def hexbytes(h):return ','.join('0x'+h[i:i+2] for i in range(0,64,2))
def repin(gate,main,size,digest):
    require(sha(gate.encode())==GATE_PIN and sha(main.encode())==MAIN_PIN,'R5 boot adapter drift')
    require(type(size) is int and 0<size<0x1f00000 and re.fullmatch(r'[0-9a-f]{64}',digest) and digest!=KERNEL_SHA,'invalid observer kernel pin or address range')
    g=replace_once(gate,'7177968UL,{'+hexbytes(KERNEL_SHA)+'}',str(size)+'UL,{'+hexbytes(digest)+'}')
    m=replace_once(main,'len>7177968UL','len>'+str(size)+'UL')
    return g,m
def compose_sfp(r5,new,new_pin):
    from atlas_r8_isolated_sd_image import verify_sfp
    verify_sfp(r5,(459949,'f2ad5a959221df2f019441cf85bbfe85579b2699af6e8add9c6460924685452e'))
    verify_sfp(new,new_pin)
    # The proven SPL reads legacy U-Boot length from its sector-512 header.
    # Preserve its entire four-copy raw region and the new complete image.
    a,b=(struct.unpack('>7I4B32s',x[262144:262208]) for x in (r5,new))
    require(a[4:6]==b[4:6] and a[7:11]==b[7:11],'changed U-Boot load or image type')
    require(0x01000000<=b[4]<b[4]+b[3]<0x02000000,'U-Boot load outside isolation range')
    combined=r5[:262144]+new[262144:]
    verify_sfp(combined,(len(combined),sha(combined)))
    return combined

def stage(r5,kernel_build,dtb,out):
    r5=r5.resolve(strict=True);kernel_build=kernel_build.resolve(strict=True);out=out.absolute()
    p=r5/'atlas-pinned-boot-source.json';require(sha(p.read_bytes())==R5_MANIFEST,'not exact R5 source profile')
    r=json.loads(p.read_text());require(r['status']=='pinned_r8_empty_linker_list_fix_candidate','wrong R5 profile')
    expected=dict(r['source_sha256']);expected.update({'board/terasic/de10-nano/qts/'+n:h for n,h in r['qts']['normalized_qts_sha256'].items()})
    for n,h in expected.items():require(sha((r5/n).read_bytes())==h,'R5 changed '+n)
    review=json.loads((kernel_build/'atlas16-isolated-kernel-review.json').read_text())
    require(review.get('status')=='embedded_isolated_initramfs_kernel_built_only' and review.get('init_fallback_removed') is True and review.get('physical_access_allowed') is False and review.get('boot_qualified') is False,'not isolated observer kernel review')
    require('ATLAS16_ISOLATION_BOOT_OBSERVER' in review['required_builtins'] and 'atlas_isolation_boot_observer' in review['linked_symbols'],'observer not linked')
    image=kernel_build/'arch/arm/boot/zImage';size=review['zimage_size'];digest=review['zimage_sha256'];pin(image,size,digest);pin(dtb,20766,DTB_SHA)
    g,m=repin((r5/GATE).read_text(),(r5/MAIN).read_text(),size,digest)
    require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'refuse overwrite')
    shutil.copytree(r5,out,symlinks=True)
    (out/GATE).write_text(g);(out/MAIN).write_text(m)
    r['source_sha256'].update({GATE:sha(g.encode()),MAIN:sha(m.encode())})
    r.update(status='pinned_r8_kernel_observer_diagnostic_only',kernel_sha256=digest,kernel_size=size,r5_manifest_sha256=R5_MANIFEST,observer_kernel_review_sha256=sha((kernel_build/'atlas16-isolated-kernel-review.json').read_bytes()))
    (out/p.name).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('r5','kernel_build','dtb','out'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))

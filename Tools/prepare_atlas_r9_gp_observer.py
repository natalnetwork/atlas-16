#!/usr/bin/env python3
"""Pure source derivation for separate R9 diagnostic; never produces boot media."""
import hashlib,re
OLD_RBF='c5508c0d4e682f50925d60dce5970b16089c92f1fb5083915196eb6d378cd330'
OLD_OBSERVER='89cf12d8daab7265b55ca5bc18d7224f440caefb5b02fbdc89cd509fcd5d8078'
OLD_KCONFIG='7104fb755ed887036caba2488ec9ce1933f85960ff18acab05179cdcf6153307'
OLD_MAKEFILE='7c06d6f0da66919226d27f72a468474842daba2d6055af78048564eb9245bd7b'
def require(x,msg):
    if not x:raise ValueError(msg)
def checked(b,h):require(hashlib.sha256(b).hexdigest()==h,'source pin drift');return b
def once(b,a,v):require(b.count(a)==1,'unexpected source anchor');return b.replace(a,v,1)
def hexarray(pin):return ','.join('0x%02x'%n for n in bytes.fromhex(pin)).encode()
def patch_observer(b,size,pin):
    checked(b,OLD_OBSERVER);require(type(size) is int and 0<size<16*1024*1024 and size%4==0 and re.fullmatch(r'[0-9a-f]{64}',pin) and pin not in (OLD_RBF,'0'*64),'invalid distinct R9 pin')
    b=once(b,hexarray(OLD_RBF),hexarray(pin));require(b.count(b'3412816')==2,'old size anchor');b=b.replace(b'3412816',str(size).encode());b=once(b,b'atlas16-r8-seed3.rbf',b'atlas16-r9-gp.rbf')
    b=once(b,b'#include "atlas_hps_bridge_owner.h"',b'#include "atlas_hps_bridge_owner.h"\n#ifdef CONFIG_ATLAS16_ISOLATED_GP_OBSERVER\n#include "atlas_hps_gp_observer_kernel.h"\n#endif')
    anchor=b' else rc=-EIO;\n#endif\nout_lease:'
    return once(b,anchor,b''' else rc=-EIO;
#ifdef CONFIG_ATLAS16_ISOLATED_GP_OBSERVER
 if(!rc){
  struct atlas_gp_result gp={};
  rc=atlas_gp_kernel_observe(owner,&lease,&gp);
  pr_info("Atlas16 R9 GP isolated result=%d samples=%u flags=%06x/%06x/%06x; no provider admission\\n",rc,gp.samples,gp.flags[0],gp.flags[1],gp.flags[2]);
 }
#endif
#endif
out_lease:''')
def patch_kconfig(b):
    checked(b,OLD_KCONFIG);return b+b'''\nconfig ATLAS16_ISOLATED_GP_OBSERVER
\tbool "Atlas16 R9 isolated hard GP status observation"
\tdepends on ATLAS16_ISOLATED_FIRST_CONFIG
\tdefault n
\thelp
\t  Only exact R9 GP-enabled image with all bridges reset. Three bounded
\t  hard FPGA manager GP challenges; no fabric AXI, DDR, or provider.
'''
def patch_makefile(b):
    checked(b,OLD_MAKEFILE);return b+b'''\n# R9 separately qualified diagnostic only.
atlas16_hps_transport-$(CONFIG_ATLAS16_ISOLATED_GP_OBSERVER) += atlas_hps_gp_observer.o atlas_hps_gp_observer_kernel.o
'''

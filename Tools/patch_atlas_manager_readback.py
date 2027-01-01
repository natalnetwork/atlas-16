"""Pin and add a passive Cyclone V FPGA-manager snapshot; no caller/effect."""
import argparse,json
from pathlib import Path
from prepare_atlas_protected_kernel import ROOT,require,sha,regular
from patch_atlas_target_bridge_readback import once
SOURCE='drivers/fpga/socfpga.c';PIN='210d5d0563639fc89d8837302588375824c197ef31d2b2a24f4e4cb5f00d089b'
HEADER='include/linux/fpga/atlas16-manager-witness.h'
HELPER=r'''
/* Atlas16 passive witness: exact registered manager under exclusive lock.
 * The existing manager mapping is used; no configuration or bridge effect.
 */
int atlas_target_socfpga_manager_readback(struct fpga_manager *mgr,
                                          struct atlas_manager_readback *out)
{
    struct socfpga_fpga_priv *priv;
    struct resource r0,r1;
    if (!out) return -EINVAL;
    memset(out,0,sizeof(*out));
    if (!mgr || mgr->mops != &socfpga_fpga_ops || !mutex_is_locked(&mgr->ref_mutex) ||
        !mgr->dev.of_node || !of_device_is_compatible(mgr->dev.of_node,"altr,socfpga-fpga-mgr"))
        return -EPERM;
    if (of_address_to_resource(mgr->dev.of_node,0,&r0) ||
        of_address_to_resource(mgr->dev.of_node,1,&r1) ||
        r0.start != 0xff706000 || resource_size(&r0) != 0x1000 ||
        r1.start != 0xffb90000 || resource_size(&r1) != 4)
        return -EINVAL;
    priv=mgr->priv;
    if (!priv || !priv->fpga_base_addr || IS_ERR(priv->fpga_base_addr))return -ENODEV;
    out->stat=socfpga_fpga_readl(priv,SOCFPGA_FPGMGR_STAT_OFST);
    out->control=socfpga_fpga_readl(priv,SOCFPGA_FPGMGR_CTL_OFST);
    out->monitor=socfpga_fpga_mon_status_get(priv);
    return 0;
}
'''
def patch(src):
    src=src.resolve(strict=True);mf=regular(src/'atlas16-source-manifest.json');m=json.loads(mf.read_text())
    require(m.get('raw_bridge_reset') and m.get('physical_access_allowed') is False and not m.get('manager_readback'),'exact raw-observer stage required')
    f=regular(src/SOURCE);require(sha(f)==PIN,'pinned manager source drift');h=src/HEADER;require(not h.exists() and not h.is_symlink(),'witness header exists')
    text=once(f.read_text(),'#include <linux/fpga/fpga-mgr.h>','#include <linux/fpga/fpga-mgr.h>\n#include <linux/fpga/atlas16-manager-witness.h>\n#include <linux/string.h>')
    text=once(text,'static int socfpga_fpga_probe(struct platform_device *pdev)',HELPER+'\nstatic int socfpga_fpga_probe(struct platform_device *pdev)')
    f.write_text(text);h.write_bytes(regular(ROOT/'Software/driver/atlas_hps_manager_readback.h').read_bytes())
    m['manager_readback']={'source_pin':PIN,'patched_sha256':sha(f),'header_sha256':sha(h),'physical_access_allowed':False}
    m['bridge_patch']['patched_files'][SOURCE]=sha(f);mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m['manager_readback']
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(patch(a.source),indent=2))

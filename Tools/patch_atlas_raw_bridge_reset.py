#!/usr/bin/env python3
"""Narrow pinned Cyclone V raw-reset witness, without changing reset API semantics.
The R6 physical trace demonstrated API status 0 on all three bridges; the
pinned generic status helper inverts readback. Use the existing mapping and
exclusive reset handle. No new mapping, reset write, or general reset change.
"""
import argparse,json
from pathlib import Path
from prepare_atlas_protected_kernel import require,sha,regular
from patch_atlas_target_bridge_readback import once
CORE='drivers/reset/core.c';HEADER='include/linux/reset.h';HPS='drivers/fpga/altera-hps2fpga.c'
PINS={CORE:'32b874564d46a84865059fe4007bb64558381b80ce7851c398583ae26641a516',HEADER:'4927bad4b09c0d8de257d925d10360e444da735659094778b3ba627df02068f7',HPS:'3d1fa8d7b884db4ca84f4cef52248e939a23dbd1eea2f3ef952124e551d99556','drivers/reset/reset-simple.c':'d52dbfb82359493641b0f4824c607e8aa6091a48db2cb4a667056e551d732c8f','drivers/reset/reset-socfpga.c':'7da5cbb331937e7647fad02e80af6f6f11bb0df497af9362f9f487a1e241530d','include/linux/reset/reset-simple.h':'89f621dbf74ee15a52f33a9f3618a3b3aaafb9c24164cf56bdb2f571c6639d0b'}
HELPER=r'''
/* Atlas16 narrow Cyclone V read-only witness. The pinned early reset driver
 * sets status_active_low even though assertion sets BRGMODRST bits. Do not
 * change the generic reset ABI or infer a raw bit from an inverted result.
 * Only the held exclusive bridge reset line and its existing mapping qualify.
 */
int atlas_socfpga_bridge_reset_readback(struct reset_control *rstc, unsigned int id)
{
    struct reset_controller_dev *rc;
    struct reset_simple_data *d;
    struct resource res;
    u32 off, raw;
    unsigned long flags;
    int api, api2, bit;
    if (IS_ERR_OR_NULL(rstc) || reset_control_is_array(rstc) ||
        rstc->shared || !rstc->acquired || id < 96 || id > 98 || rstc->id != id)
        return -EINVAL;
    rc = rstc->rcdev;
    if (!rc || rc->ops != &reset_simple_ops || !rc->of_node ||
        !of_device_is_compatible(rc->of_node, "altr,rst-mgr"))
        return -ENODEV;
    if (of_address_to_resource(rc->of_node, 0, &res) || res.start != 0xffd05000 ||
        resource_size(&res) != 0x1000 ||
        of_property_read_u32(rc->of_node, "altr,modrst-offset", &off) || off != 0x10)
        return -EINVAL;
    d = container_of(rc, struct reset_simple_data, rcdev);
    if (!d->membase || d->active_low || !d->status_active_low)
        return -EOPNOTSUPP;
    api = reset_control_status(rstc);
    spin_lock_irqsave(&d->lock, flags);
    raw = readl(d->membase + 3 * sizeof(u32)); /* existing BRGMODRST bank */
    spin_unlock_irqrestore(&d->lock, flags);
    api2 = reset_control_status(rstc);
    bit = !!(raw & BIT(id - 96));
    if (api < 0 || api != api2 || api != !bit)
        return -EIO; /* uncertain observation, do not normalize */
    pr_info("Atlas16 raw bridge reset id=%u reg=%08x bit=%u api=%d\n", id, raw, bit, api);
    return bit;
}
'''
def patch(src):
    src=src.resolve(strict=True);mf=regular(src/'atlas16-source-manifest.json');m=json.loads(mf.read_text())
    require(m.get('isolation_observer') is True and m.get('bridge_patch') and m.get('physical_access_allowed') is False and not m.get('raw_bridge_reset'),'exact opt-in observer source stage required')
    for n,h in PINS.items():require(sha(regular(src/n))==h,'raw witness source drift: '+n)
    old={n:(src/n).read_text() for n in (CORE,HEADER,HPS)}
    c=once(old[CORE],'#include <linux/reset-controller.h>','#include <linux/reset-controller.h>\n#include <linux/reset/reset-simple.h>\n#include <linux/of_address.h>')
    c=once(c,'EXPORT_SYMBOL_GPL(reset_control_status);','EXPORT_SYMBOL_GPL(reset_control_status);\n'+HELPER)
    h=once(old[HEADER],'int reset_control_status(struct reset_control *rstc);','int reset_control_status(struct reset_control *rstc);\nint atlas_socfpga_bridge_reset_readback(struct reset_control *rstc, unsigned int id);')
    b=once(old[HPS],'\tstate = reset_control_status(priv->bridge_reset);','\tstate = atlas_socfpga_bridge_reset_readback(priv->bridge_reset,\n\t\tout->role == AB_LW ? 97 : out->role == AB_H2F ? 96 : 98);')
    b=once(b,' * Do not interpret status polarity here; target reset driver and\n * actual hardware require separate qualification. */',' * Raw bridge-reset bit from pinned exclusive controller; the generic\n * inverted API is checked separately, not used as the raw bit. */')
    for n,v in ((CORE,c),(HEADER,h),(HPS,b)):(src/n).write_text(v)
    outputs={n:sha(src/n) for n in (CORE,HEADER,HPS)}
    m['raw_bridge_reset']={'source_pins':PINS,'patched_files':outputs,'physical_access_allowed':False}
    m['bridge_patch']['patched_files'][HPS]=outputs[HPS]
    mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m['raw_bridge_reset']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(patch(a.source),indent=2,sort_keys=True))

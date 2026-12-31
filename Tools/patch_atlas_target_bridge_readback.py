"""Exact source-only bridge witness patch for official MiSTer v5.15.1 pin.

No runtime bridge command. Refuse source drift/duplicate patch. The
staged kernel must still have a qualified protected board provider.
"""
import argparse,json,shutil
from pathlib import Path
from prepare_atlas_protected_kernel import COMMIT,ARCHIVE_SHA,sha,regular,require
ROOT=Path(__file__).resolve().parents[1]
PINS={
    'drivers/fpga/altera-hps2fpga.c':'a4f1cbdc4f6e07e2a1b7db4a8ba29ba7c4291163cbb0ada0f05cc2eb3e2baa1b',
    'drivers/fpga/altera-fpga2sdram.c':'0b63c99a7761b147c324e7084e04ed5a1538e3c398013fc65c9c61f731912ea2',
    'drivers/fpga/fpga-bridge.c':'17d7ed4abdd48e867d545a510a896630e37eab6c57c4f8dbf9548056ace9bf5a',
    'drivers/fpga/socfpga.c':'e91fde65f44d32d3b490c6d8d3fb4a6d03a636156dd85ef0b39bd1db8388d63f',
    'drivers/reset/reset-socfpga.c':'7da5cbb331937e7647fad02e80af6f6f11bb0df497af9362f9f487a1e241530d',
    'drivers/reset/reset-simple.c':'d52dbfb82359493641b0f4824c607e8aa6091a48db2cb4a667056e551d732c8f',
}
def once(s,old,new):
    require(s.count(old)==1,'source patch anchor missing or ambiguous: '+old[:60])
    return s.replace(old,new,1)
def common(s):
    s=once(s,'#include <linux/fpga/fpga-bridge.h>','#include <linux/fpga/fpga-bridge.h>\n#include <linux/fpga/atlas16-bridge-witness.h>\n#include <linux/string.h>')
    return s
def hps(s):
    s=common(s)
    s=once(s,'static unsigned int l3_remap_shadow;','static unsigned int l3_remap_shadow;\nstatic bool atlas_remap_shadow_written;')
    s=once(s,'\t\tspin_unlock_irqrestore(&l3_remap_lock, flags);','\t\tatlas_remap_shadow_written = ret == 0;\n\t\tspin_unlock_irqrestore(&l3_remap_lock, flags);')
    s=once(s,'static const struct of_device_id altera_fpga_of_match[] = {','''/* Atlas16: report raw reset controller status plus advisory L3
 * shadow, NOT physical reset/drain/remap proof. Caller owns bridge.
 * Do not interpret status polarity here; target reset driver and
 * actual hardware require separate qualification. */
int atlas_target_hps_bridge_readback(struct fpga_bridge *bridge,
                                    struct atlas_bridge_readback *out)
{
\tstruct altera_hps2fpga_data *priv;
\tunsigned long flags;
\tint state;
\tif (!out)
\t\treturn -EINVAL;
\tmemset(out, 0, sizeof(*out));
\tif (!bridge || bridge->br_ops != &altera_hps2fpga_br_ops ||
\t    !mutex_is_locked(&bridge->mutex))
\t\treturn -EPERM;
\tpriv = bridge->priv;
\tif (priv == &lwhps2fpga_data)
\t\tout->role = AB_LW;
\telse if (priv == &hps2fpga_data)
\t\tout->role = AB_H2F;
\telse if (priv == &fpga2hps_data)
\t\tout->role = AB_F2H;
\telse
\t\treturn -ENODEV;
\tstate = reset_control_status(priv->bridge_reset);
\tif (state < 0 || state > 1) {
\t\tmemset(out, 0, sizeof(*out));
\t\treturn state < 0 ? state : -EIO;
\t}
\tout->flags = AB_RESET_RAW;
\tout->reset_status = state;
\tout->remap_mask = priv->remap_mask;
\tif (priv->remap_mask) {
\t\tspin_lock_irqsave(&l3_remap_lock, flags);
\t\tif (atlas_remap_shadow_written) {
\t\t\tout->flags |= AB_REMAP_SHADOW;
\t\t\tout->remap_shadow = l3_remap_shadow & priv->remap_mask;
\t\t}
\t\tspin_unlock_irqrestore(&l3_remap_lock, flags);
\t}
\treturn 0;
}
EXPORT_SYMBOL_GPL(atlas_target_hps_bridge_readback);

static const struct of_device_id altera_fpga_of_match[] = {''')
    s=once(s,'\tof_id = of_match_device(altera_fpga_of_match, dev);','''\t/* No automatic enable/disable prior to protected drain proof. */
\tif (of_find_property(dev->of_node, "bridge-enable", NULL))
\t\treturn -EPERM;
\tof_id = of_match_device(altera_fpga_of_match, dev);''')
    s=once(s,'\t\t.name\t= "altera_hps2fpga_bridge",','\t\t.name\t= "altera_hps2fpga_bridge",\n\t\t.suppress_bind_attrs = true,')
    # Remove legacy auto-enable code and now-unused enable declaration;
    # rejecting property before probe is deliberate on this dedicated profile.
    s=once(s,'\tu32 enable;\n','')
    a=s.index('\tif (!of_property_read_u32(dev->of_node, "bridge-enable", &enable)) {')
    b=s.index('\n\tbr = devm_fpga_bridge_create',a)
    s=s[:a]+s[b:]
    return s
def f2s(s):
    s=common(s)
    s=once(s,'\tstruct regmap *sdrctl;\n\tint mask;','\tstruct regmap *sdrctl;\n\tstruct regmap *sysmgr;\n\tu32 mask;')
    s=once(s,'\tint value;\n\n\tregmap_read(priv->sdrctl, ALT_SDR_CTL_FPGAPORTRST_OFST, &value);\n\n\treturn (value & priv->mask) == priv->mask;', '''\tunsigned int value;
\tint ret;

\tret = regmap_read(priv->sdrctl, ALT_SDR_CTL_FPGAPORTRST_OFST, &value);
\tif (ret)
\t\treturn ret;
\tvalue &= ALT_SDR_CTL_FPGAPORTRST_PORTRSTN_MSK;
\tif (!value)
\t\treturn 0;
\tif (value == priv->mask)
\t\treturn 1;
\treturn -EIO; /* partial/unexpected bits are neither state */''')
    s=once(s,'static const struct of_device_id altera_fpga_of_match[] = {','''/* Exact F2SDRAM control bits and checked current handoff.
 * No mask inferred and no action taken. Caller owns bridge. */
int atlas_target_f2s_bridge_readback(struct fpga_bridge *bridge,
                                    struct atlas_bridge_readback *out)
{
\tstruct alt_fpga2sdram_data *priv;
\tunsigned int handoff, ports;
\tint ret;
\tif (!out)
\t\treturn -EINVAL;
\tmemset(out, 0, sizeof(*out));
\tif (!bridge || bridge->br_ops != &altera_fpga2sdram_br_ops ||
\t    !mutex_is_locked(&bridge->mutex))
\t\treturn -EPERM;
\tpriv = bridge->priv;
\tret = regmap_read(priv->sysmgr, SYSMGR_ISWGRP_HANDOFF3, &handoff);
\tif (ret)
\t\treturn ret;
\tret = regmap_read(priv->sdrctl, ALT_SDR_CTL_FPGAPORTRST_OFST, &ports);
\tif (ret)
\t\treturn ret;
\tout->role = AB_F2S;
\tout->flags = AB_PORT_BITS | AB_HANDOFF;
\tout->handoff_at_probe = priv->mask;
\tout->handoff_now = handoff;
\tout->enabled_ports = ports & ALT_SDR_CTL_FPGAPORTRST_PORTRSTN_MSK;
\treturn 0;
}
EXPORT_SYMBOL_GPL(atlas_target_f2s_bridge_readback);

static const struct of_device_id altera_fpga_of_match[] = {''')
    s=once(s,'\tu32 enable;\n','')
    s=once(s,'\tpriv = devm_kzalloc(dev, sizeof(*priv), GFP_KERNEL);','''\t/* Do not change SDRAM traffic at probe, even to disable it:
\t * preloader handoff and independent all-master drain are
\t * separate protected prerequisites. */
\tif (of_find_property(dev->of_node, "bridge-enable", NULL))
\t\treturn -EPERM;
\tpriv = devm_kzalloc(dev, sizeof(*priv), GFP_KERNEL);''')
    s=once(s,'\tregmap_read(sysmgr, SYSMGR_ISWGRP_HANDOFF3, &priv->mask);','''\tpriv->sysmgr = sysmgr;
\tret = regmap_read(sysmgr, SYSMGR_ISWGRP_HANDOFF3, &priv->mask);
\tif (ret)
\t\treturn ret;
\tif (!priv->mask || (priv->mask & ~ALT_SDR_CTL_FPGAPORTRST_PORTRSTN_MSK))
\t\treturn -EINVAL; /* no guessed or zero port mask */''')
    a=s.index('\tif (!of_property_read_u32(dev->of_node, "bridge-enable", &enable)) {')
    b=s.index('\n\treturn ret;',a)
    s=s[:a]+s[b:]
    s=once(s,'\t\t.name\t= "altera_fpga2sdram_bridge",','\t\t.name\t= "altera_fpga2sdram_bridge",\n\t\t.suppress_bind_attrs = true,')
    return s
def bridge(s):
    s=once(s,'\tbridge->info = info;\n\n\tif (!mutex_trylock(&bridge->mutex))','\tif (!mutex_trylock(&bridge->mutex))')
    return once(s,'\tdev_dbg(&bridge->dev, "get\\n");','\t/* Only the successful owner may change image information. */\n\tbridge->info = info;\n\tdev_dbg(&bridge->dev, "get\\n");')
def manager(s):
    return once(s,'\t\t.name\t= "socfpga_fpga_manager",','\t\t.name\t= "socfpga_fpga_manager",\n\t\t.suppress_bind_attrs = true,')
def patch(src):
    mf=regular(src/'atlas16-source-manifest.json');m=json.loads(mf.read_text())
    require(m.get('commit')==COMMIT and m.get('archive_sha256')==ARCHIVE_SHA and
            m.get('physical_access_allowed') is False and 'bridge_patch' not in m,'not a fresh pinned candidate stage')
    header=src/'include/linux/fpga/atlas16-bridge-witness.h'
    require(not header.exists() and not header.is_symlink(),'readback header already exists')
    funcs={
        'drivers/fpga/altera-hps2fpga.c':hps,
        'drivers/fpga/altera-fpga2sdram.c':f2s,
        'drivers/fpga/fpga-bridge.c':bridge,
        'drivers/fpga/socfpga.c':manager,
    }
    # Validate every input before modifying anything. Retain the exact
    # reset driver source pins without attempting to modify polarity.
    for name,pin in PINS.items():
        require(sha(src/name)==pin,'target source drift: '+name)
    outputs={name:fn((src/name).read_text()) for name,fn in funcs.items()}
    for name,content in outputs.items():(src/name).write_text(content)
    shutil.copyfile(regular(ROOT/'Software/driver/atlas_hps_bridge_readback.h'),header)
    patch_manifest={'source_pins':PINS,'patched_files':{name:sha(src/name) for name in outputs},
                    'header_sha256':sha(header),'physical_access_allowed':False}
    m['bridge_patch']=patch_manifest;mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    print(json.dumps(patch_manifest,indent=2,sort_keys=True))
    return patch_manifest
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args()
    patch(a.source.absolute())
if __name__=='__main__':main()

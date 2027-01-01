"""Opt-in first-config completion monitor polling, exact pinned source only.
No bridge change, no retry. Trace the first failing completion phase.
"""
import argparse,json
from pathlib import Path
from prepare_atlas_protected_kernel import require,sha,regular
from patch_atlas_target_bridge_readback import once
from patch_atlas_manager_readback import SOURCE
PIN='2200e0fcd40da211288eeee943595a0059b81289aa36b8395dd4f73cc4ba3da5'
POLL=r'''
static int socfpga_fpga_wait_for_config_done(struct socfpga_fpga_priv *priv)
{
    unsigned i;u32 mon=0;int ret=-ETIMEDOUT;
    /* The manager formerly depended on a GPIO interrupt armed only after
     * the last image word. Read the hardware completion levels directly.
     * Successful completion REQUIRES both nSTATUS and CONF_DONE; a lost
     * interrupt is not a configuration error. No data is retransmitted.
     */
    socfpga_fpga_disable_irqs(priv);
    for(i=0;i<100;i++){
        mon=socfpga_fpga_mon_status_get(priv);
        if(!(mon&SOCFPGA_FPGMGR_MON_FPGA_POWER_ON)||
           !(mon&SOCFPGA_FPGMGR_MON_NSTATUS)||
           (mon&(SOCFPGA_FPGMGR_MON_CRC_ERROR|SOCFPGA_FPGMGR_MON_PR_ERROR))){ret=-EIO;break;}
        if(mon&SOCFPGA_FPGMGR_MON_CONF_DONE){ret=0;break;}
        if(i!=99)usleep_range(1000,2000);
    }
    pr_info("Atlas16 isolated completion phase=conf_done rc=%d mon=%08x samples=%u\n",ret,mon,i<100?i+1:100);
    return ret;
}
'''
TRACE=r'''
static void atlas_completion_trace(struct socfpga_fpga_priv *priv,const char *phase,int rc)
{
    pr_info("Atlas16 isolated completion phase=%s rc=%d stat=%08x ctl=%08x mon=%08x dclkstat=%08x\n",phase,rc,
      socfpga_fpga_readl(priv,SOCFPGA_FPGMGR_STAT_OFST),
      socfpga_fpga_readl(priv,SOCFPGA_FPGMGR_CTL_OFST),
      socfpga_fpga_mon_status_get(priv),
      socfpga_fpga_readl(priv,SOCFPGA_FPGMGR_DCLKSTAT_OFST));
}
'''
def patch_text(s):
 a=s.index('static int socfpga_fpga_wait_for_config_done(');b=s.index('static int socfpga_fpga_cfg_mode_get(',a);require('wait_for_completion_interruptible_timeout' in s[a:b],'wrong original monitor wait');s=s[:a]+POLL+'\n'+s[b:]
 s=once(s,'static void socfpga_fpga_enable_irqs(', 'static void __maybe_unused socfpga_fpga_enable_irqs(')
 s=once(s,'static int socfpga_fpga_ops_configure_complete(',TRACE+'\nstatic int socfpga_fpga_ops_configure_complete(')
 s=once(s,'\tstatus = socfpga_fpga_wait_for_config_done(priv);\n\tif (status)\n\t\treturn status;', '\tatlas_completion_trace(priv,"data_written",0);\n\tstatus = socfpga_fpga_wait_for_config_done(priv);\n\tif (status) {\n\t\tatlas_completion_trace(priv,"conf_done_failed",status);\n\t\tsocfpga_fpga_clr_bitsl(priv,SOCFPGA_FPGMGR_CTL_OFST,SOCFPGA_FPGMGR_CTL_AXICFGEN);\n\t\treturn status;\n\t}')
 s=once(s,'\tif (socfpga_fpga_dclk_set_and_wait_clear(priv, 4))\n\t\treturn -ETIMEDOUT;', '\tstatus=socfpga_fpga_dclk_set_and_wait_clear(priv,4);\n\tatlas_completion_trace(priv,"dclk",(int)status);\n\tif(status)return status;')
 s=once(s,'\tif (socfpga_fpga_wait_for_state(priv, SOCFPGA_FPGMGR_STAT_USER_MODE))\n\t\treturn -ETIMEDOUT;', '\tstatus=socfpga_fpga_wait_for_state(priv,SOCFPGA_FPGMGR_STAT_USER_MODE);\n\tatlas_completion_trace(priv,"user_mode",(int)status);\n\tif(status)return status;')
 return s
def patch(src):
 src=src.resolve(strict=True);mf=regular(src/'atlas16-source-manifest.json');m=json.loads(mf.read_text());f=regular(src/SOURCE)
 require(m.get('first_config_state_wait') and m.get('physical_access_allowed') is False and not m.get('config_done_poll'),'first-config stage required')
 require(sha(f)==PIN and m['first_config_state_wait']['patched_sha256']==PIN,'unexpected exact state-wait source')
 f.write_text(patch_text(f.read_text()));h=sha(f);m['config_done_poll']={'source_pin':PIN,'patched_sha256':h,'physical_access_allowed':False};m['manager_readback']['patched_sha256']=h;m['bridge_patch']['patched_files'][SOURCE]=h
 # Record both exact phases in the manifest. The state equality patch remains embedded in this source.
 m['first_config_state_wait']['patched_sha256']=h
 mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m['config_done_poll']
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(patch(a.source),indent=2))

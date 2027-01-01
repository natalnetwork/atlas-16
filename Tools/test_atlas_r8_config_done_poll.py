#!/usr/bin/env python3
"""Exercise exact replacement completion function using fake monitor sequences."""
import sys,tempfile,subprocess
from pathlib import Path
from patch_atlas_r8_config_done_poll import POLL
pre=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
#define SOCFPGA_FPGMGR_MON_FPGA_POWER_ON 0x800
#define SOCFPGA_FPGMGR_MON_NSTATUS 1
#define SOCFPGA_FPGMGR_MON_CONF_DONE 2
#define SOCFPGA_FPGMGR_MON_CRC_ERROR 8
#define SOCFPGA_FPGMGR_MON_PR_ERROR 0x40
#define pr_info(...) ((void)0)
struct socfpga_fpga_priv{u32 values[128];int n,i,disabled;};
static void socfpga_fpga_disable_irqs(struct socfpga_fpga_priv*p){p->disabled++;}
static u32 socfpga_fpga_mon_status_get(struct socfpga_fpga_priv*p){assert(p->i<128);return p->values[p->i++<p->n?p->i-1:p->n-1];}
static void usleep_range(int a,int b){assert(a==1000&&b==2000);}
'''
post=r'''
int main(void){struct socfpga_fpga_priv p={{0x803},1,0,0};assert(!socfpga_fpga_wait_for_config_done(&p)&&p.i==1);p=(struct socfpga_fpga_priv){{0x801,0x801,0x803},3,0,0};assert(!socfpga_fpga_wait_for_config_done(&p)&&p.i==3);p=(struct socfpga_fpga_priv){{0x801},1,0,0};assert(socfpga_fpga_wait_for_config_done(&p)==-ETIMEDOUT&&p.i==100);u32 bad[]={0,0x800,0x802,0x80b,0x843,3};for(unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++){p=(struct socfpga_fpga_priv){{bad[i]},1,0,0};assert(socfpga_fpga_wait_for_config_done(&p)==-EIO&&p.i==1);}puts("PASS already-high done, delayed done, bounded timeout and six invalid statuses");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'t.c').write_text(pre+POLL+post);subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(p/'t.c'),'-o',str(p/'t')],check=True);subprocess.run([str(p/'t')],check=True)

#!/usr/bin/env python3
"""Compare exact state enum, not overlapping bits (host fixture)."""
import sys,tempfile,subprocess
from pathlib import Path
from patch_atlas_first_config_state_wait import patch_text
source=Path(sys.argv[1]).read_text();fixed=patch_text(source)
fn=fixed[fixed.index('static int socfpga_fpga_wait_for_state'):fixed.index('static void socfpga_fpga_enable_irqs')]
pre=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
typedef uint32_t u32;
struct socfpga_fpga_priv {u32 state;};
static int polls;
static u32 socfpga_fpga_state_get(struct socfpga_fpga_priv *p){polls++;return p->state;}
static void msleep(int x){(void)x;}
'''
post=r'''
int main(void){for(u32 expected=1;expected<=4;expected*=2)for(u32 actual=0;actual<=7;actual++){struct socfpga_fpga_priv p={actual};polls=0;int rc=socfpga_fpga_wait_for_state(&p,expected);assert(rc==(actual==expected?0:-ETIMEDOUT));assert(polls==(rc?3:1));}puts("PASS 24 exact manager state/timeout cases");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'t.c').write_text(pre+fn+post);subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(p/'t.c'),'-o',str(p/'t')],check=True);subprocess.run([str(p/'t')],check=True)

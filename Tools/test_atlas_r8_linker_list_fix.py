#!/usr/bin/env python3
"""Compile the actual fixed source function with mock bind operations."""
import pathlib,subprocess,sys,tempfile
from atlas_r8_linker_list_fix import P,OLD,NEW
from review_atlas_r8_isolated_uart import review
old,new,log=map(pathlib.Path,sys.argv[1:4]);a=(old/P).read_text();b=(new/P).read_text();assert b.replace(NEW,OLD,1)==a
fn=b[b.index('int lists_bind_drivers('):b.index('\nint device_bind_driver(',b.index('int lists_bind_drivers('))]
prefix=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
struct driver_info { const char *name; int result; };
struct udevice { int unused; };
static uintptr_t lo,hi;static unsigned calls;
#define ll_entry_start(t,n) ((t *)lo)
#define ll_entry_end(t,n) ((t *)hi)
#define dm_warn(...) ((void)0)
static int device_bind_by_name(struct udevice *p,bool pre,struct driver_info *e,struct udevice **out){(void)p;(void)pre;(void)out;calls++;return e->result;}
'''
suffix=r'''
int main(void){struct driver_info e[3]={{"x",0},{"y",-EPERM},{"z",-ENOENT}};lo=(uintptr_t)e;hi=lo;calls=0;assert(lists_bind_drivers(0,1)==0&&calls==0);hi=lo-8;assert(lists_bind_drivers(0,1)==-EINVAL&&calls==0);hi=lo+1;assert(lists_bind_drivers(0,1)==-EINVAL&&calls==0);hi=lo+sizeof(e[0]);assert(lists_bind_drivers(0,1)==0&&calls==1);hi=lo+sizeof(e);calls=0;assert(lists_bind_drivers(0,1)==-ENOENT&&calls==3);e[0].result=-EIO;calls=0;assert(lists_bind_drivers(0,1)==-EIO&&calls==3);e[2].result=-EACCES;calls=0;assert(lists_bind_drivers(0,1)==-EACCES&&calls==3);puts("PASS seven source function guard/error cases");}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d);c=p/'test.c';c.write_text(prefix+fn+suffix);subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Wextra','-Werror',str(c),'-o',str(p/'t')],check=True);subprocess.run([str(p/'t')],check=True)
r=review(log.read_text());assert r['expected_uart_sequence'] and len(r['readbacks'])==2 and not r['physical_access_allowed'];assert 'Atlas16 SPL INIT 36 PLATDATA RETURN=00000000' in log.read_text();print('PASS actual R5 successful isolated UART within strict marker review')

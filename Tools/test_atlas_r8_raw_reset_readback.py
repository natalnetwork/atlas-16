#!/usr/bin/env python3
"""Host-compile the exact narrow raw reset helper with fake register data."""
import sys,tempfile,subprocess
from pathlib import Path
from patch_atlas_raw_bridge_reset import HELPER
PREFIX=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
#define EOPNOTSUPP 95
#define BIT(n) (1u<<(n))
#define IS_ERR_OR_NULL(p) (!(p))
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define spin_lock_irqsave(l,f) ((void)(l),(f)=0)
#define spin_unlock_irqrestore(l,f) ((void)(l),(void)(f))
#define pr_info(...) ((void)0)
typedef uint32_t u32;
struct device_node { bool match; };
struct resource { unsigned long start,end; };
struct reset_controller_dev { const void *ops; struct device_node *of_node; };
struct reset_simple_data { struct reset_controller_dev rcdev; bool active_low,status_active_low; void *membase; int lock; };
struct reset_control { struct reset_controller_dev *rcdev; unsigned id; bool shared,acquired,array; };
static int reset_simple_ops;static unsigned long base=0xffd05000,range=0x1000;static u32 offset=0x10,reg=7;static int force=-1,reads;
static bool reset_control_is_array(struct reset_control *r){return r->array;}
static bool of_device_is_compatible(struct device_node *n,const char *c){(void)c;return n&&n->match;}
static int of_address_to_resource(struct device_node*n,int i,struct resource*r){(void)n;(void)i;r->start=base;r->end=base+range-1;return 0;}
static unsigned long resource_size(struct resource*r){return r->end-r->start+1;}
static int of_property_read_u32(struct device_node*n,const char*s,u32*p){(void)n;(void)s;*p=offset;return 0;}
static int reset_control_status(struct reset_control*r){return force<0?!(reg&BIT(r->id-96)):force;}
static u32 readl(void *p){assert(p==(void*)0x100c);reads++;return reg;}
'''
SUFFIX=r'''
int main(void){struct device_node n={true};struct reset_simple_data d={{&reset_simple_ops,&n},false,true,(void*)0x1000,0};struct reset_control r={&d.rcdev,96,false,true,false};unsigned checks=0;
for(unsigned bits=0;bits<8;bits++)for(unsigned id=96;id<=98;id++){reg=bits;r.id=id;assert(atlas_socfpga_bridge_reset_readback(&r,id)==!!(bits&BIT(id-96)));checks++;}
reg=7;r.id=96;assert(atlas_socfpga_bridge_reset_readback(&r,96)==1);r.id=98;assert(atlas_socfpga_bridge_reset_readback(&r,98)==1);r.id=96;int before=reads;
assert(atlas_socfpga_bridge_reset_readback(&r,95)<0);assert(atlas_socfpga_bridge_reset_readback(&r,97)<0);r.shared=true;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);r.shared=false;r.acquired=false;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);r.acquired=true;r.array=true;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);r.array=false;n.match=false;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);n.match=true;base++;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);base--;offset++;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);offset--;range--;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);range++;d.active_low=true;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);d.active_low=false;d.status_active_low=false;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);d.status_active_low=true;assert(reads==before);
force=1;assert(atlas_socfpga_bridge_reset_readback(&r,96)<0);puts("PASS 24 exhaustive raw bridge states, 2 asserted checks and 12 rejected mismatches");}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'t.c').write_text(PREFIX+HELPER+SUFFIX);subprocess.run(['cc','-std=gnu11','-Wall','-Wextra','-Werror',str(p/'t.c'),'-o',str(p/'t')],check=True);subprocess.run([str(p/'t')],check=True)

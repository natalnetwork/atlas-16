#!/usr/bin/env python3
"""Read-only initial review of an exported device-tree property directory.

This is NOT proof that the booted kernel honored the reservation, that
firmware relinquished the region or that the HPS bridge is safe. The
result cannot authorize hardware access. No base address is invented.
"""
from pathlib import Path
import argparse,struct,json,sys
SIZE=128*1024*1024
BOARD_DDR_END=1024*1024*1024
WINDOW=b'natalnetwork,atlas16-ddr-window'
OWNER=b'natalnetwork,atlas16-ddr-owner'

def require(c,msg):
    if not c:raise ValueError(msg)

def prop(node,key):
    p=node/key
    require(not p.is_symlink() and p.is_file(),f'missing/unsafe {key} in {node.name}')
    with p.open('rb') as f:raw=f.read(65537)
    require(len(raw)<=65536,f'oversized DT property {key}')
    return raw

def cells(raw):
    require(len(raw)>0 and len(raw)%4==0,'malformed device-tree cells')
    return struct.unpack('>'+str(len(raw)//4)+'I',raw)

def one(node,key):
    a=cells(prop(node,key));require(len(a)==1,f'expected one {key} cell')
    return a[0]

def strings(node,key):
    if not (node/key).exists():return []
    a=prop(node,key);require(a and a[-1:]==b'\0','missing DT string terminator')
    return a[:-1].split(b'\0')

def enabled(node):return strings(node,'status') in ([],[b'okay'],[b'ok'])

def value(words):
    result=0
    for w in words:result=(result<<32)|w
    return result

def regions(node,a,s):
    w=cells(prop(node,'reg'));require(len(w)%(a+s)==0,'malformed reg tuple')
    out=[]
    for i in range(0,len(w),a+s):
        base=value(w[i:i+a]);length=value(w[i+a:i+a+s]);require(length>0,'empty reg range')
        require(base+length<=1<<64,'reg range overflow');out.append((base,length))
    return out

def directories(node):
    for p in node.iterdir():
        require(not p.is_symlink(),'symlink inside DT directory')
        if p.is_dir():yield p

def walk(node):
    yield node
    for p in directories(node):yield from walk(p)

def review(root):
    root=root.resolve(strict=True);require(root.is_dir(),'DT root missing')
    reserve=root/'reserved-memory';require(reserve.is_dir() and not reserve.is_symlink() and enabled(reserve),'reserved-memory node missing or disabled')
    a=one(root,'#address-cells');s=one(root,'#size-cells')
    require(a in (1,2) and s in (1,2),'unsupported root cell widths')
    require(one(reserve,'#address-cells')==a and one(reserve,'#size-cells')==s and prop(reserve,'ranges')==b'','reserved-memory must match root cell widths and identity mapping')
    children=list(directories(reserve));matches=[p for p in children if WINDOW in strings(p,'compatible')]
    require(len(matches)==1,'need exactly one Atlas DDR reservation');window=matches[0]
    require(enabled(window),'Atlas DDR reservation is disabled')
    require(strings(window,'compatible')==[WINDOW],'reservation must not be a shared DMA pool')
    require(prop(window,'no-map')==b'','exclusive no-map reservation required')
    require(not any((window/k).exists() for k in ('reusable','linux,cma-default','linux,dma-default','size','alloc-ranges')),'reservation cannot be reused or dynamically allocated')
    reg=regions(window,a,s);require(len(reg)==1,'need one contiguous reserved range')
    base,size=reg[0];require(size==SIZE and base%32==0 and base+size<=BOARD_DDR_END,'wrong size/alignment or outside fitted DDR3')
    memory=[]
    for child in directories(root):
        if enabled(child) and strings(child,'device_type')==[b'memory']:memory.extend(regions(child,a,s))
    require(sum(lo<=base and base+size<=lo+length for lo,length in memory)==1,'range not uniquely contained in declared memory')
    for other in children:
        if other==window or not enabled(other):continue
        require((other/'reg').is_file(),f'unresolved dynamic sibling: {other.name}; require separate boot-time evidence')
        for lo,length in regions(other,a,s):require(base+size<=lo or base>=lo+length,f'overlapping reserved range: {other.name}')
    handle=one(window,'phandle');require(handle not in (0,0xffffffff),'invalid reservation phandle')
    users=[];owners=[]
    for node in walk(root):
        found=[one(node,k) for k in ('phandle','linux,phandle') if (node/k).exists()]
        if found:
            require(len(set(found))==1,'conflicting phandle encodings')
            if found[0]==handle:owners.append(node)
        if (node/'memory-region').exists() and handle in cells(prop(node,'memory-region')):users.append(node)
    require(owners==[window],'ambiguous reservation phandle')
    require(len(users)==1,'reservation must have exactly one explicit owner')
    owner=users[0];require(strings(owner,'compatible')==[OWNER] and cells(prop(owner,'memory-region'))==(handle,),'wrong owner or ambiguous owner memory')
    current=owner
    while current!=root:
        require(enabled(current),'reservation owner disabled');current=current.parent
    return {'status':'device_tree_review_only','candidate_base_byte':base,'candidate_base_line':base//32,'size_bytes':size,'physical_access_allowed':False,'requires_boot_kernel_reservation_and_bridge_validation':True}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dt_property_directory',type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.dt_property_directory),indent=2))
    except (ValueError,OSError,RecursionError) as e:sys.exit(f'FAIL: {e}')

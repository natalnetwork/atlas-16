#!/usr/bin/env python3
"""Restrict exact R9 DTB for no-aperture LW control-only diagnostic.
File-only metadata change; no boot/physical permission."""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,string,BRIDGES,MANAGER
BASE_SHA='42d81b1cd74482d2c9a7f44e3009346ea3348c00c30b8006d3c997b271c78209'
TOOL_PINS={'fdtget':'e35762888837cc0bab37d373dd69c1cb8b5b271dcab8e0a290dfebb7ae24f7cc',
           'fdtput':'bf17d680f6b098ad92f9f2a509ca1827eb60c5ba5106fa0e26488023595c4f01'}
KEEP=set(BRIDGES.values())|{MANAGER, '/soc/clkmgr@ffd04000',
    '/soc/cache-controller@fffef000','/soc/l3regs@0xff800000',
    '/soc/sram@ffff0000','/soc/rstmgr@ffd05000',
    '/soc/snoop-control-unit@fffec000','/soc/sdr@ffc25000',
    '/soc/sysmgr@ffd08000','/soc/timer@fffec600','/soc/timer0@ffc08000',
    '/soc/timer1@ffc09000','/soc/timer2@ffd00000','/soc/timer3@ffd01000',
    '/soc/serial0@ffc02000','/soc/watchdog@ffd02000'}
ROOT_DISABLE={'/leds','/i2c_gpio'}
MARKER='r10-lw-control-only-v1'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def memreserve(raw):
    require(len(raw)>=40,'truncated FDT header')
    magic,total,off_struct,off_strings,off_rsv,version,lastver,bootcpu,len_strings,len_struct=struct.unpack_from('>10I',raw)
    require(magic==0xd00dfeed and 40<=off_rsv<=total<=len(raw) and off_rsv%8==0 and off_struct<=total and off_strings<=total and version>=17 and lastver<=17,'invalid FDT header')
    rows=[]
    for pos in range(off_rsv,min(off_struct,off_strings),16):
        require(pos+16<=min(off_struct,off_strings) and len(rows)<256,'invalid reserve table')
        pair=struct.unpack_from('>QQ',raw,pos)
        if pair==(0,0):return rows
        require(pair[1]>0,'invalid reserve range');rows.append(pair)
    raise ValueError('unterminated reserve table')
def expected(base):
    require(base['/']['model']==string('Terasic DE10-nano'),'wrong board')
    require(base['/atlas16-kio@ff240000']['status']==string('disabled') and base['/atlas16-ddr-owner']['status']==string('disabled'),'provider unexpectedly enabled')
    top={n for n in base if n.startswith('/soc/') and n.count('/')==2}
    require(KEEP<=top and ROOT_DISABLE<=base.keys(),'incomplete base inventory')
    require(all(base[b].get('status')==string('okay') and 'bridge-enable' not in base[b] for b in BRIDGES.values()),'base bridge status drift')
    new={k:dict(v) for k,v in base.items()}
    for n in (top-KEEP)|ROOT_DISABLE:new[n]['status']=string('disabled')
    new['/chosen']['atlas16,lw-control-diagnostic']=string(MARKER)
    return new
def verify_tree(base,actual):
    exp=expected(base)
    require(exp.keys()==actual.keys(),'unexpected node set')
    for n in exp:require(exp[n]==actual[n],'unexpected property delta: '+n)
    return {'disabled_optional_nodes':sorted(n for n in exp if exp[n].get('status')==string('disabled') and base[n].get('status')!=string('disabled')),
            'retained_soc_nodes':sorted(KEEP),'provider_qualified':False,'alternate_master_proven':False,'physical_access_allowed':False}
def stage(base,out,get,put):
    require(base.is_file() and not base.is_symlink() and sha(base.read_bytes())==BASE_SHA,'not exact R9 DTB')
    for name,path in [('fdtget',get),('fdtput',put)]:
        require(path.is_file() and sha(path.read_bytes())==TOOL_PINS[name],'wrong pinned tool '+name)
    require(not out.exists() and not out.is_symlink(),'output exists')
    raw=base.read_bytes(); b=fdt_tree(base,str(get));exp=expected(b)
    with out.open('xb') as f:f.write(raw)
    for n,props in exp.items():
        for k,v in props.items():
            if b[n].get(k)!=v:
                require(k in ('status','atlas16,lw-control-diagnostic') and v.endswith(b'\0'),'unexpected requested delta')
                subprocess.run([str(put),'-t','s',str(out),n,k,v[:-1].decode()],check=True)
    r=verify_tree(b,fdt_tree(out,str(get)))
    require(memreserve(raw)==memreserve(out.read_bytes())==[(0,4096)],'memory reservation drift')
    r.update(base_sha256=BASE_SHA,candidate_sha256=sha(out.read_bytes()),marker=MARKER,status='metadata_candidate_only')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('out',type=Path);p.add_argument('--fdtget',type=Path,required=True);p.add_argument('--fdtput',type=Path,required=True);a=p.parse_args();print(json.dumps(stage(a.base,a.out,a.fdtget,a.fdtput),indent=2,sort_keys=True))

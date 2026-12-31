#!/usr/bin/env python3
"""Read-only review of the exported HPS boot evidence, not proof of access."""
import argparse,json,re,sys,tarfile,tempfile
from pathlib import Path,PurePosixPath
from verify_hps_ddr_reservation import review as review_dt

MAX_FILES=20000
MAX_FILE=1024*1024
MAX_TOTAL=64*1024*1024
ROOT='atlas16-boot-evidence'
TOP={'identity-and-state.txt','iomem-memory.txt','boot-memory.txt'}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def unpack(archive,target):
    """Only materialize bounded regular files/dirs inside a disposable tree."""
    seen=set();total=0
    with tarfile.open(archive,mode='r:*') as z:
        for i,m in enumerate(z):
            require(i<MAX_FILES,'too many evidence entries')
            p=PurePosixPath(m.name)
            require(not p.is_absolute() and p.parts and p.parts[0]==ROOT and '..' not in p.parts,'unsafe evidence archive path')
            require(p not in seen,'duplicate evidence entry');seen.add(p)
            rel=p.parts[1:]
            require(m.isdir() or m.isreg(),'unsafe nonregular archive member')
            require(not rel or rel[0]=='device-tree' or (len(rel)==1 and rel[0] in TOP),'unexpected evidence archive member')
            dest=target.joinpath(*rel)
            if m.isdir():
                dest.mkdir(parents=True,exist_ok=True);continue
            require(bool(rel) and 0<=m.size<=MAX_FILE,'invalid evidence file size')
            total+=m.size;require(total<=MAX_TOTAL,'evidence archive exceeds total limit')
            f=z.extractfile(m);require(f is not None,'missing evidence content')
            data=f.read(MAX_FILE+1);require(len(data)==m.size,'truncated evidence content')
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    require(all((target/n).is_file() for n in TOP),'missing evidence report')

def read_text(path):return path.read_text(encoding='utf-8',errors='strict')

def field(text,name):
    values=re.findall(rf'^{re.escape(name)}=(.*)$',text,re.M)
    require(len(values)==1,f'missing/duplicate evidence field {name}')
    return values[0]

BRIDGE_ROLES={
    'lwhps2fpga':b'altr,socfpga-lwhps2fpga-bridge',
    'hps2fpga':b'altr,socfpga-hps2fpga-bridge',
    'fpga2hps':b'altr,socfpga-fpga2hps-bridge',
    'fpga2sdram':b'altr,socfpga-fpga2sdram-bridge',
    'manager':b'altr,socfpga-fpga-mgr',
}

def node_status(p):
    status=p/'status'
    if not status.exists():return 'default-okay'
    raw=status.read_bytes()
    if raw in (b'okay\0',b'ok\0'):return 'okay'
    if raw==b'disabled\0':return 'disabled'
    if raw==b'reserved\0' or raw==b'fail\0' or re.fullmatch(rb'fail-[a-zA-Z0-9._-]+\0',raw):
        return 'unavailable'
    return 'malformed'

def review_bridge_nodes(dt):
    """DT declarations only. Never infer live bridge/manager state,
    complete F2SDRAM mask isolation, ownership, reset or drain."""
    matches={role:[] for role in BRIDGE_ROLES}
    soc=dt/'soc'
    if soc.is_dir():
        for prop in soc.rglob('compatible'):
            if not prop.is_file():continue
            raw=prop.read_bytes()
            parts=(raw[:-1] if raw.endswith(b'\0') else raw).split(b'\0')
            roles=[role for role,compat in BRIDGE_ROLES.items() if compat in parts]
            if not roles:continue
            for role in roles:
                valid=raw.endswith(b'\0') and all(parts) and len(roles)==1 and parts.count(BRIDGE_ROLES[role])==1
                matches[role].append((prop.parent,valid))
    nodes={};blockers=[]
    for role,items in matches.items():
        path=None
        if not items:status='missing'
        elif len(items)!=1 or not items[0][1]:status='ambiguous'
        else:
            p=items[0][0];path=p.relative_to(dt).as_posix()
            status=node_status(p)
            # Effective child enablement cannot outlive an unavailable
            # parent. The root and soc default to available if omitted.
            for parent in p.parents:
                if parent==dt.parent:break
                if node_status(parent) not in ('okay','default-okay'):
                    status='parent-unavailable';break
        nodes[role]={'path':path,'status':status}
        # Explicit enabled bridge declarations are required for an
        # auditable dedicated profile; the standard manager has an
        # implicit okay status in the known baseline DT.
        if status!='okay' and not (role=='manager' and status=='default-okay'):
            blockers.append(f'{role}: {status}')
    return {'nodes':nodes,'blockers':blockers,'declared_topology_ready':not blockers,
            'runtime_state_verified':False,'physical_access_allowed':False,
            'requires_precise_bridge_readback_and_handoff_mask':True}

def review(root):
    dt=root/'device-tree';identity=read_text(root/'identity-and-state.txt')
    kind=field(identity,'kind');arch=field(identity,'arch');kernel=field(identity,'kernel')
    require(kind in ('synthetic-fixture','live-read-only'),'unknown evidence kind')
    require(re.fullmatch(r'armv7\w*|armv8l',arch),'not a Cyclone V HPS ARM report')
    model=(dt/'model').read_bytes().replace(b'\0',b' ').decode('utf-8',errors='strict').strip()
    compatible=(dt/'compatible').read_bytes().replace(b'\0',b' ').decode('utf-8',errors='strict').strip()
    require(re.search(r'de10[-_ ]?nano',model+' '+compatible,re.I),'DE10-Nano DT identity missing')
    require(field(identity,'model').strip()==model and field(identity,'compatible').strip()==compatible,'conflicting DT/identity report')
    ranges=[]
    for line in read_text(root/'iomem-memory.txt').splitlines():
        m=re.fullmatch(r'\s*([0-9a-fA-F]+)-([0-9a-fA-F]+)\s*:\s*(.*?)\s*',line)
        if m:
            start,end=int(m[1],16),int(m[2],16)+1
            require(start<end<=1<<64,'malformed physical resource range')
            ranges.append((start,end,m[3]))
    ram=[(a,b) for a,b,n in ranges if n.casefold()=='system ram']
    visible=bool(ram and any(b-a>1 for a,b in ram) and all(b-a>1 for a,b in ram))
    try:window=review_dt(dt);dt_error=None
    except (ValueError,OSError) as exc:window=None;dt_error=str(exc)
    exclusion=None
    if window and visible:
        lo=window['candidate_base_byte'];end=lo+window['size_bytes']
        exclusion=all(end<=a or lo>=b for a,b in ram)
    cmdline=re.findall(r'^memory-related command line:[ \t]*(.*?)[ \t]*$',identity,re.M)
    require(len(cmdline)==1,'missing or ambiguous memory command line evidence')
    # Preserve only the collected memory arguments. They are evidence, not
    # authority to claim a no-map owner or choose a physical aperture.
    arguments=[x for x in cmdline[0].split() if re.fullmatch(r'(?:mem|memmap|cma)=\S+',x)]
    def optional(name,pattern):
        vals=re.findall(rf'^{re.escape(name)}=(.*)$',identity,re.M)
        require(len(vals)<=1,'duplicate optional boot-profile field '+name)
        if not vals or vals[0]=='unavailable':return None
        require(re.fullmatch(pattern,vals[0]) is not None,'malformed boot-profile field '+name)
        return vals[0]
    root_profile=optional('root-profile',r'diagnostic-ddr-v1')
    boot_id=optional('boot-id',r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
    mister_count=optional('mister-process-count',r'[0-9]{1,6}')
    menu_hash=optional('menu-rbf-sha256',r'[0-9a-f]{64}')
    dt_profile=None
    profile_prop=dt/'chosen/atlas16,boot-profile'
    if profile_prop.exists():
        require(profile_prop.read_bytes()==b'diagnostic-ddr-v1\0','unexpected dedicated DT profile marker')
        dt_profile='diagnostic-ddr-v1'
    states=identity.split('FPGA bridge/manager state (read only):',1)
    require(len(states)==2,'missing bridge/manager state evidence')
    return {'status':'boot_evidence_review_only','kind':kind,'arch':arch,'kernel':kernel,'model':model,
            'memory_cmdline':arguments,'iomem_visible':visible,'system_ram_ranges':[{'start':a,'end_exclusive':b} for a,b in ram] if visible else [],
            'dt_window_review_passed':window is not None,'dt_window_review_error':dt_error,'dt_window':window,
            'candidate_excluded_from_system_ram':exclusion,'root_profile':root_profile,'dt_profile':dt_profile,'boot_id':boot_id,
            'mister_process_count':int(mister_count) if mister_count is not None else None,'menu_rbf_sha256':menu_hash,'bridge_manager_report':states[1].strip().splitlines(),
            'bridge_topology':review_bridge_nodes(dt),
            'physical_access_allowed':False,'requires_verified_live_firmware_ownership_and_bridge_binding':True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);unpack(a.archive,root);print(json.dumps(review(root),indent=2))
    except (ValueError,OSError,tarfile.TarError,RecursionError) as exc:sys.exit(f'FAIL: {exc}')
if __name__=='__main__':main()

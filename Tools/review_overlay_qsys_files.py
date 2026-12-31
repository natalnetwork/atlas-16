#!/usr/bin/env python3
"""Fail-closed review of generated ATB1 source/metadata/named HDL wiring.

No Qsys invocation, TCl execution, device-file operations or fit permission.
Unrecognized vendor serialization fails this narrow structural review.
"""
import argparse,contextlib,io,hashlib,json,re,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_overlay_qsys import MODULE,INSTANCE,COMPONENT,OFFSET,SPAN,STAGE_A,derive
from verify_hps_ddr_generated import review as review_ddr
from verify_extended_hps import require

ENDPOINT=INSTANCE+'.slave'
MAPS=(('hps_0','h2f_lw_axi_master'),('hps_0_bridges','h2f_lw'),('hps_0_arm_a9_0','altera_axi_master'),('hps_0_arm_a9_1','altera_axi_master'))
# Exact interface contract, deliberately independent of the Tcl component.
SLAVE={'address':('Input',6),'read':('Input',1),'write':('Input',1),'byteenable':('Input',4),'writedata':('Input',32),'readdata':('Output',32),'waitrequest':('Output',1)}
DEVICE={k:('Output' if d=='Input' else 'Input',w) for k,(d,w) in SLAVE.items()}
DEVICE.update(lease_valid=('Output',1),drained=('Output',1),session_ready=('Output',1))
STATUS={'protocol_fault':('Output',1),'armed':('Output',1),'drained':('Output',1)}
SUPERVISOR={'lease_request':('Input',1)}
INTERFACES={'clock_sink':('clock_sink',{'clk':('Input',1)},{}),
            'device_clock':('clock_sink',{'clk':('Input',1)},{}),
            'reset_sink':('reset_sink',{'reset':('Input',1)},{'associatedClock':'clock_sink','synchronousEdges':'DEASSERT'}),
            'slave':('avalon_slave',SLAVE,{'addressUnits':'WORDS','addressAlignment':'NATIVE','addressSpan':'64',
               'bitsPerSymbol':'8','isBigEndian':'false','associatedClock':'clock_sink','associatedReset':'reset_sink',
               'maximumPendingReadTransactions':'0','maximumPendingWriteTransactions':'0','readLatency':'0',
               'readWaitTime':'0','writeWaitTime':'0','holdTime':'0','setupTime':'0'}),
            'device_link':('conduit_end',DEVICE,{'associatedClock':'device_clock'}),
            'supervisor':('conduit_end',SUPERVISOR,{'associatedClock':'device_clock'}),
            'host_status':('conduit_end',STATUS,{'associatedClock':'clock_sink','associatedReset':'reset_sink'})}
EXPORTED={'overlay_device_clk_clk':('Input',1)}
for prefix,roles in (('overlay_device',DEVICE),('overlay_supervisor',SUPERVISOR),('overlay_host',STATUS)):
    EXPORTED.update({prefix+'_'+role:desc for role,desc in roles.items()})
CDC_EXPORTS={'d_clk':'overlay_device_clk_clk','lease_request':'overlay_supervisor_lease_request',
    'target_lease_valid':'overlay_device_lease_valid','d_drained':'overlay_device_drained',
    'd_session_ready':'overlay_device_session_ready','h_protocol_fault':'overlay_host_protocol_fault',
    'h_armed':'overlay_host_armed','h_drained':'overlay_host_drained'}
CDC_EXPORTS.update({'d_avs_'+role:'overlay_device_'+role for role in SLAVE})
RESET_SOURCES={'clk_0.clk_reset','hps_0_bridges.h2f_reset'}
IDENT=r'[A-Za-z_]\w*'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def one(items,label):
    require(len(items)==1,'missing or ambiguous '+label);return items[0]
def props(i):
    ps=i.findall('parameter');value={p.get('name'):p.findtext('value') for p in ps}
    require(len(value)==len(ps),'duplicate interface properties');return value
def port_roles(i):
    ps=i.findall('port');value={p.findtext('role'):(p.findtext('direction'),int(p.findtext('width'))) for p in ps}
    require(len(value)==len(ps),'duplicate port roles');return value
def iface(root,mod,name):
    return one(root.findall(f".//module[@name='{mod}']/interface[@name='{name}']"),mod+'.'+name)
def bounds(block):
    base=int(block.findtext('baseAddress'),0);span=int(block.findtext('span'),0)
    require(base>=0 and span>0 and base+span<=2**32,'invalid address range');return base,span
def map_block(i,name):
    return one([b for b in i.findall('memoryBlock') if b.findtext('name')==name],i.get('name')+': '+name)

def metadata_review(root):
    component=one(root.findall(f".//module[@name='{INSTANCE}']"),INSTANCE)
    require(component.get('kind')==COMPONENT,'wrong generated overlay component')
    require(len(root.findall(f".//module[@kind='{COMPONENT}']"))==1,'multiple overlay components')
    require({i.get('name') for i in component.findall('interface')}==set(INTERFACES) and len(component.findall('interface'))==len(INTERFACES),
            'unexpected overlay interface')
    for name,(kind,roles,expected) in INTERFACES.items():
        i=one(component.findall(f"interface[@name='{name}']"),name)
        require(i.get('kind')==kind and port_roles(i)==roles,'wrong overlay interface ports '+name)
        p=props(i)
        for k,v in expected.items():require(p.get(k)==v,f'wrong overlay property {name}.{k}')
        if name=='slave':require(p.get('waitrequestAllowance','0')=='0','nonzero Avalon waitrequest allowance')
        if name in ('device_link','supervisor'):require(not p.get('associatedReset'),'unexpected device reset association')
    observed=[]
    for mod in root.findall('.//module'):
        for i in mod.findall('interface'):
            hits=[b for b in i.findall('memoryBlock') if b.findtext('name')==ENDPOINT]
            if hits:
                require(len(hits)==1,'duplicate overlay address map');observed.append((mod.get('name'),i.get('name')))
    require(sorted(observed)==sorted(MAPS),'overlay address-map alias or missing master')
    cpu_containers=[]
    for mod,name in MAPS:
        i=iface(root,mod,name);base=OFFSET;allowed_container=None
        bridge=map_block(i,'mm_bridge_0.s0')
        bridge_base,bridge_size=bounds(bridge)
        if mod.startswith('hps_0_arm_'):
            allowed_container=map_block(i,'hps_0_bridges.axi_h2f_lw')
            cbase,cspan=bounds(allowed_container);cpu_containers.append((cbase,cspan))
            require(cspan>=OFFSET+SPAN,'overlay not within LW container')
            base+=cbase
            require(bridge_base==cbase and bridge_size==OFFSET,'existing LW bridge changed')
        else:require(bridge_base==0 and bridge_size==OFFSET,'existing LW bridge changed')
        entry=map_block(i,ENDPOINT)
        require(bounds(entry)==(base,SPAN),'wrong generated overlay address/span '+mod+'.'+name)
        for b in i.findall('memoryBlock'):
            if b is entry or b is allowed_container:continue
            start,size=bounds(b);require(start+size<=base or start>=base+SPAN,'overlay address collision '+str(b.findtext('name')))
    require(len(cpu_containers)==2 and cpu_containers[0]==cpu_containers[1],'ARM LW containers disagree')
    cs=root.findall('connection')
    # All overlay ingress topology is explicit. No generated wiring from
    # another Avalon endpoint or exported conduit into the supervisor.
    attached=[c for c in cs if c.get('start','').startswith(INSTANCE+'.') or c.get('end','').startswith(INSTANCE+'.')]
    expected={('avalon','hps_0_bridges.h2f_lw',ENDPOINT),('clock','clk_0.clk',INSTANCE+'.clock_sink'),
              *{('reset',source,INSTANCE+'.reset_sink') for source in RESET_SOURCES}}
    require(len(attached)==len(expected) and {(c.get('kind'),c.get('start'),c.get('end')) for c in attached}==expected,'unexpected ingress clock/reset/route')
    aperture=one([c for c in attached if c.get('end')==ENDPOINT],ENDPOINT)
    require(int(aperture.findtext('parameter[@name="baseAddress"]/value'),0)==OFFSET,'wrong direct connection offset')
    c=one([c for c in cs if c.get('end')=='hps_0_bridges.h2f_lw_axi_clock'],'HPS LW clock')
    require(c.get('kind')=='clock' and c.get('start')=='clk_0.clk','HPS LW clock not identical to ingress')
    # Independent Stage A schema is the expected native LW AXI interface.
    stage=ET.parse(STAGE_A).getroot()
    wanted=port_roles(iface(stage,'hps_0','h2f_lw_axi_master'))
    for mod,name in MAPS[:2]:
        i=iface(root,mod,name);p=props(i)
        require(port_roles(i)==wanted and p.get('associatedClock')=='h2f_lw_axi_clock' and p.get('associatedReset')=='h2f_reset',
                'generated HPS LW native port contract changed')
    return wanted

def balanced(source,start):
    """Return parenthesized body and next index; tolerate nested parameters."""
    require(start<len(source) and source[start]=='(','missing HDL parenthesis')
    depth=1;quote=False;escape=False
    for at in range(start+1,len(source)):
        ch=source[at]
        if quote:
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch=='"':quote=False
            continue
        if ch=='"':quote=True
        elif ch=='(':depth+=1
        elif ch==')':
            depth-=1
            if depth==0:return source[start+1:at],at+1
    raise ValueError('unbalanced HDL')
def named_values(body):
    at=0;values={}
    while at<len(body):
        match=re.match(r'\s*\.('+IDENT+r')\s*\(',body[at:])
        require(match is not None,'unsupported generated named connection')
        name=match[1];require(name not in values,'duplicate named HDL connection '+name)
        expr,at=balanced(body,at+match.end()-1)
        values[name]=re.sub(r'\s+','',expr)
        comma=re.match(r'\s*,\s*',body[at:])
        if comma:at+=comma.end()
        else:
            require(not body[at:].strip(),'unsupported HDL connection separator');break
    return values
def instances(source,kind):
    rows=[]
    for m in re.finditer(r'\b'+re.escape(kind)+r'\b\s*',source):
        at=m.end();parameters={}
        if at<len(source) and source[at]=='#':
            marker=re.match(r'#\s*\(',source[at:]);require(marker is not None,'unsupported HDL parameters')
            body,at=balanced(source,at+marker.end()-1);parameters=named_values(body)
        name=re.match(r'\s*('+IDENT+r')\s*\(',source[at:])
        if not name:continue
        body,end=balanced(source,at+name.end()-1)
        require(re.match(r'\s*;',source[end:]) is not None,'unsupported generated instance termination')
        rows.append((name[1],parameters,named_values(body)))
    return rows

def reset_binding(body,reset,expected_inputs):
    controllers=[x for x in instances(body,'altera_reset_controller') if x[2].get('reset_out')==reset]
    controller=one(controllers,'reset controller HDL');rp=controller[1];ri=controller[2]
    n=len(expected_inputs)
    require(rp.get('NUM_RESET_INPUTS')==str(n) and rp.get('OUTPUT_RESET_SYNC_EDGES')=='"deassert"' and
            int(rp.get('SYNC_DEPTH','0'),0)>=2,'wrong reset controller synchronization')
    require(ri.get('clk')=='clk_clk','wrong reset controller clock')
    require({ri.get(f'reset_in{i}') for i in range(n)}==expected_inputs,'combined reset physical binding missing or wrong polarity')
    for k,val in ri.items():
        ix=re.fullmatch(r'reset_in(\d+)',k)
        if ix and int(ix[1])>=n:require(val in ("1'b0","1'd0","0"),'unexpected additional reset input')
    return controller

def hps_binding(body,ps,wires,ip,axi,module_name):
    # These are observed Standard 25.1 HPS instance port names from the
    # earlier generated R2 profile, not guessed SOPCINFO role names.
    def internal(net,w):
        require(re.fullmatch(IDENT,net or '') is not None and net not in ps and wires.get(net)==w,'wrong internal HPS HDL net '+str(net))
        return net
    hps=one(instances(body,module_name+'_hps_0'),'HPS HDL instance')
    require(hps[0]=='hps_0' and hps[2].get('h2f_lw_axi_clk')=='clk_clk','HPS HDL LW clock mismatch')
    hp=hps[2];hps_reset=internal(hp.get('h2f_rst_n'),1);used={hps_reset}
    for role,(_,width) in axi.items():
        net=internal(hp.get('h2f_lw_'+role.upper()),width)
        require(net=='hps_0_h2f_lw_axi_master_'+role,'unexpected HPS AXI net identity '+role)
        require(net not in used,'aliased HPS AXI HDL wire '+role);used.add(net)
        require(ip.get('hps_0_h2f_lw_axi_master_'+role)==net,'HPS AXI not connected to overlay fabric '+role)
    agent_reset=internal(ip.get('hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset'),1)
    require(agent_reset!=hps_reset,'HPS agent reset controller absent')
    # The HPS AXI agent must itself receive HPS reset, either alone (R2)
    # or as part of the combined controller in a future derivative.
    controller=one([x for x in instances(body,'altera_reset_controller') if x[2].get('reset_out')==agent_reset],'HPS agent reset controller')
    n=controller[1].get('NUM_RESET_INPUTS')
    require(n in ('1','2'),'wrong HPS agent reset count')
    expected={'~'+hps_reset}
    if n=='2':expected.add('~reset_reset_n')
    reset_binding(body,agent_reset,expected)
    return hps_reset,agent_reset

def hdl_review(path,axi,module_name=MODULE):
    source=re.sub(r'/\*.*?\*/|//[^\n]*','',path.read_text(),flags=re.S)
    h=re.search(r'\bmodule\s+'+re.escape(module_name)+r'\s*\(',source)
    require(h is not None,'missing generated top')
    header,end=balanced(source,h.end()-1)
    body=source[end:source.index('endmodule',end)]
    ps={}
    for d,hi,lo,n in re.findall(r'\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*('+IDENT+r')',header):
        require(n not in ps,'duplicate generated top port');ps[n]=(d.capitalize(),abs(int(hi)-int(lo))+1 if hi else 1)
    require({n:desc for n,desc in ps.items() if n.startswith('overlay_')}==EXPORTED,'wrong overlay exported top ports')
    require(not any('h_avs_' in n or 'overlay_ingress_slave_' in n for n in ps),'raw host bus export')
    cdc=one(instances(body,COMPONENT),'overlay component HDL')
    require(cdc[0]==INSTANCE and not cdc[1],'wrong generated overlay instance')
    p=cdc[2]
    require(set(p)==set(CDC_EXPORTS)|{'h_clk','reset'}|{'h_avs_'+r for r in SLAVE},'missing or extra CDC HDL connections')
    for port,net in CDC_EXPORTS.items():require(p.get(port)==net,'wrong CDC export binding '+port)
    require(p.get('h_clk')=='clk_clk','wrong CDC host HDL clock')
    wires={}
    for hi,lo,n in re.findall(r'\bwire\s+(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*('+IDENT+r')\s*;',body):
        require(n not in wires,'duplicate internal net declaration');wires[n]=abs(int(hi)-int(lo))+1 if hi else 1
    def internal(net,w):
        require(re.fullmatch(IDENT,net or '') is not None and net not in ps and wires.get(net)==w,'wrong internal HDL net '+str(net))
        return net
    reset=internal(p.get('reset'),1)
    icnames=set();nets={}
    for role,(_,width) in SLAVE.items():
        net=internal(p.get('h_avs_'+role),width)
        match=re.fullmatch(r'(mm_interconnect_\d+)_'+INSTANCE+r'_slave_'+role,net)
        require(match is not None,'unrecognized ingress fabric binding '+role)
        icnames.add(match[1]);nets[role]=net
    require(len(icnames)==1,'multiple overlay fabric instances')
    icname=next(iter(icnames));ic=one(instances(body,module_name+'_'+icname),'LW HDL fabric')
    require(ic[0]==icname,'wrong LW HDL fabric instance');ip=ic[2]
    for role,net in nets.items():require(ip.get(INSTANCE+'_slave_'+role)==net,'overlay held bus not connected to fabric '+role)
    require(ip.get('clk_0_clk_clk')=='clk_clk' and ip.get(INSTANCE+'_reset_sink_reset_bridge_in_reset_reset')==reset,
            'overlay fabric clock/reset mismatch')
    hps_reset,agent_reset=hps_binding(body,ps,wires,ip,axi,module_name)
    require(reset!=hps_reset,'HPS reset polarity or controller missing')
    controller=reset_binding(body,reset,{'~reset_reset_n','~'+hps_reset})
    return {'fabric_instance':icname,'reset_controller_instance':controller[0],'hps_agent_reset_net':agent_reset,'native_axi_wire_count':len(axi)}

def qip_references(text):
    """Treat QIP as data. Standard 25.1 R2 repeats HPS pre-sources
    once in HPS_ISW_FILE and once in MISC_FILE; not duplicate RTL."""
    pattern=r'\[file join \$::quartus\(qip_path\) "([^"]+)"\]'
    refs=re.findall(pattern,text)
    named=re.findall(r'-name\s+([A-Z_]+)\s+'+pattern,text)
    require(refs and [ref for _,ref in named]==refs,'unrecognized QIP file reference')
    by_path={}
    for role,ref in named:by_path.setdefault(ref,[]).append(role)
    for ref,roles in by_path.items():
        if len(roles)==1:continue
        require(ref.startswith('submodules/') and ref.endswith(('.pre.c','.pre.h','.pre.xml')) and
                sorted(roles)==['HPS_ISW_FILE','MISC_FILE'],'unexpected duplicate QIP path '+ref)
    return refs

def review_files(root:Path):
    require(not root.is_symlink(),'symlink profile root rejected')
    root=root.resolve(strict=True);require(root.is_dir(),'profile root must be a directory')
    require(not any(p.is_symlink() for p in root.rglob('*')),'source/generated symlink rejected')
    # Regenerate canonical source with trusted local scripts rather than
    # accepting a modified Tcl/RTL pair plus matching generated copy.
    with tempfile.TemporaryDirectory(prefix='atlas-overlay-review-') as tmp:
        expected=Path(tmp)/'source'
        with contextlib.redirect_stdout(io.StringIO()):derive(expected)
        paths=[p.relative_to(expected) for p in expected.rglob('*') if p.is_file()]
        for rel in paths:
            p=root/rel;require(p.is_file() and p.read_bytes()==(expected/rel).read_bytes(),'changed or missing canonical source '+str(rel))
        require({p.relative_to(root) for p in (root/'ip').rglob('*') if p.is_file()}==
                {p for p in paths if p.parts[0]=='ip'},'extra IP source in profile')
    gen=root/MODULE/'synthesis';metadata=root/(MODULE+'.sopcinfo');hdl=gen/(MODULE+'.v')
    require(metadata.is_file() and hdl.is_file(),'generated metadata or HDL missing')
    require(metadata.stat().st_size<20_000_000 and hdl.stat().st_size<10_000_000,'unexpected generated file size')
    require(b'<!DOCTYPE' not in metadata.read_bytes().upper(),'DOCTYPE in generated metadata rejected')
    outcome=review_ddr(metadata,hdl,native_pointer=True,module_name=MODULE)
    axi=metadata_review(ET.parse(metadata).getroot())
    outcome.update(hdl_review(hdl,axi))
    qip=gen/(MODULE+'.qip');require(qip.is_file(),'generated QIP missing')
    refs=qip_references(qip.read_text())
    for ref in refs:require((gen/ref).resolve().is_relative_to(root) and (gen/ref).is_file(),'broken/untrusted QIP reference')
    sources={}
    for src in (root/'ip').rglob('*.sv'):
        actual=gen/'submodules'/src.name
        require(actual.is_file() and actual.read_bytes()==src.read_bytes(),'missing/stale generated '+src.name)
        require(refs.count('submodules/'+src.name)==1,'custom source not uniquely in QIP '+src.name)
        sources[src.name]=sha(actual)
    require(len(sources)==6 and refs.count(MODULE+'.v')==1,'incomplete generated QIP source inventory')
    # Preserve the older mailbox review but never mislabel its address
    # or extent as a new ATB1 aperture.
    outcome['existing_mailbox_candidate_physical_base']=outcome.pop('candidate_physical_base')
    outcome['existing_mailbox_span_bytes']=outcome.pop('span_bytes')
    outcome.update(status='overlay_generated_review_only',relative_offset_bytes=OFFSET,span_bytes=SPAN,
        generated_reset_sources=sorted(RESET_SOURCES),custom_source_sha256=sources,qip_sha256=sha(qip),
        generated_axi_completion_proven=False,upstream_drained_proven=False,physical_access_allowed=False)
    return outcome

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('qsys_root',type=Path);a=p.parse_args()
    try:print(json.dumps(review_files(a.qsys_root),indent=2,sort_keys=True))
    except (ValueError,OSError,TypeError,ET.ParseError) as e:sys.exit('FAIL: '+str(e))

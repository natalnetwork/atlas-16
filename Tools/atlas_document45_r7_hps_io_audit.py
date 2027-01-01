#!/usr/bin/env python3
"""Read-only accounting of R7 vendor aliases, unconstrained pins and MTBF.
This does not change constraints, excuse hard HPS IO, or authorize hardware.
"""
import argparse,collections,csv,io,json,re
from pathlib import Path
from review_atlas_afsm_fit_evidence import require
from review_atlas_document45_hid_fit import kit_rows
from review_atlas_document45_r7_coverage import archive,review,CORNERS

VENDOR='atlas_file_document_hps_hps_0_hps_io_border.sdc'
DDR='hps_sdram_p0.sdc'
KINDS={'Unconstrained Input Ports':'input_ports','Unconstrained Output Ports':'output_ports',
       'Unconstrained Input Port Paths':'input_paths','Unconstrained Output Port Paths':'output_paths'}
def load_inputs(fit,kit,details,detailkit):
    checked=review(fit,kit,details,detailkit)
    require(checked['reports_complete'] and checked['reset_scope']['scope_pass'],'canonical coverage incomplete')
    rows,_=kit_rows(kit);a=archive(details)
    vendor=[v for k,v in rows.items() if k.endswith('/'+VENDOR)]
    require(len(vendor)==1,'vendor SDC not unique')
    return {'vendor':vendor[0],'top':rows['rtl/atlas_file_document_continuity_board_top.sv'],
            'ignored':a['ignored_sdc.rpt'],'unconstrained':a['unconstrained.rpt'],'endpoints':a['constraint_endpoints.tsv'],
            **{'mtbf_'+s:a['mtbf_'+s+'.rpt'] for s in CORNERS}}
def table_fields(line):
    return [x.strip() for x in line.split(';')[1:-1]] if line.startswith(';') and line.endswith(';') else []
def vendor_aliases(vendor,top,ignored):
    pairs=re.findall(r'\.hps_0_(hps_io_hps_io_\w+)\((HPS_[A-Z0-9_]+(?:\[\d+\])?)\)',top.decode())
    aliases=dict(pairs)
    require(len(pairs)==len(aliases)==len(set(aliases.values()))==48,'top HPS alias inventory')
    original={}
    for line_num,line in enumerate(vendor.decode().splitlines(),1):
        m=re.fullmatch(r'set_false_path -from (\*|\[get_ports (\w+)\]) -to (\*|\[get_ports (\w+)\])',line)
        require(m is not None and bool(m[2])!=bool(m[4]),'unrecognized vendor directive')
        alias=m[2] or m[4]
        require(alias in aliases,'unknown vendor alias')
        original[line_num]=(alias,'from' if m[2] else 'to')
    require(len(original)==72 and {a for a,k in original.values()}==set(aliases),'vendor alias coverage')
    actual={};ddr=[]
    for l in ignored.decode().splitlines():
        f=table_fields(l);locations=[s for s in f if re.fullmatch(r'\S+\.sdc:\d+',s)]
        if not locations:continue
        require(len(locations)==1,'ambiguous ignored location')
        file,num=locations[0].rsplit(':',1);num=int(num)
        if file==DDR:
            require(f[0]=='set_false_path','unexpected DDR exception kind')
            ddr.append(num);continue
        require(file==VENDOR and f[0]=='set_false_path' and num not in actual,'unknown/duplicate ignored directive')
        m=re.search(r';\s*-(from|to)\s*;\s*\[get_ports \{(hps_io_hps_io_\w+)\}\]',l)
        require(m is not None,'missing vendor direction/alias')
        actual[num]=(m[2],m[1])
    require(actual==original and sorted(ddr)==[551,552],'ignored SDC does not match exact generated aliases')
    return aliases
def classify(port):
    if port.startswith('HPS_'):return 'hps'
    if port.startswith('altera_reserved_'):return 'jtag'
    return 'fpga'
def unconstrained_report(raw,aliases):
    allrows=collections.defaultdict(list);counts={};phase=kind=None;clocks=set()
    for l in raw.decode().splitlines():
        f=table_fields(l)
        if not f:continue
        if len(f)==1:
            name=f[0]
            if name in ('Setup Analysis','Hold Analysis'):phase=name.split()[0];kind=None
            elif name in KINDS and phase:kind=KINDS[name]
            elif name=='Clock Status Summary':kind=None
            else:kind=None
            continue
        if phase is None and len(f)==3 and f[0] in KINDS:
            require(f[1]==f[2] and f[1].isdigit(),'setup/hold summary counts differ')
            counts[KINDS[f[0]]]=int(f[1]);continue
        if phase is None and len(f)==4 and f[-1]=='Unconstrained':clocks.add(f[0]);continue
        if not phase or not kind:continue
        if f[0] in ('Input Port','Output Port','From'):continue
        require(len(f)==(3 if kind.endswith('paths') else 2),'unexpected unconstrained table row')
        allrows[(phase,kind)].append(f)
    require(set(counts)==set(KINDS.values()) and len(clocks)==3,'unconstrained summary incomplete')
    require(clocks=={'HPS_I2C0_SCLK','HPS_I2C1_SCLK','HPS_USB_CLKOUT'},'unexpected unconstrained clocks')
    out={}
    for k,n in counts.items():
        summaries=[]
        for phase in ('Setup','Hold'):
            rows=allrows[(phase,k)];require(len(rows)==n,'unconstrained table count mismatch')
            idx=1 if k=='output_paths' else 0
            c=collections.Counter()
            for f in rows:
                port=f[idx];group=classify(port);c[group]+=1
                if group=='hps':
                    require(port in aliases.values(),'unknown HPS pin in report')
                    if k.endswith('paths'):
                        other=f[1-idx]
                        require(other.startswith('HPS_') or 'hps_io' in other,'HPS vendor path touches non-HPS logic')
            summaries.append(dict(c))
        require(summaries[0]==summaries[1],'setup/hold classification mismatch')
        out[k]=summaries[0]
    out['clocks']=sorted(clocks)
    return out
def mtbf_report(endpoints,reports):
    ep=list(csv.DictReader(io.StringIO(endpoints.decode()),delimiter='\t'))
    controls={r['register'] for r in ep if r['kind']=='control' and r['role']=='destination'}
    require(len(controls)==26,'unexpected control endpoints')
    out={}
    for s,content in reports.items():
        rows=[]
        for l in content.decode().splitlines():
            f=table_fields(l)
            if len(f)==5 and f[-1] in ('Yes','No'):rows.append(f)
        require(len(rows)==32 and len({x[1] for x in rows})==32,'missing or duplicate MTBF chain')
        yes={x[1] for x in rows if x[-1]=='Yes' and x[2]==x[3]=='Greater than 1 Billion'}
        no=[dict(source=x[0],destination=x[1]) for x in rows if x[-1]=='No' and x[2]==x[3]=='Not Calculated']
        require(yes==controls and len(no)==6,'unqualified expected MTBF control or unknown chain')
        m=re.search(r'Worst Case Available Settling Time: ([0-9.]+) ns',content.decode())
        require(m is not None and float(m[1])>0,'missing settling time')
        out[s]=dict(calculated_controls=len(yes),not_calculated=len(no),uncomputed=no,settling_ns=float(m[1]))
    require(set(out)==set(CORNERS),'missing MTBF model')
    return out
def audit_inputs(data):
    aliases=vendor_aliases(data['vendor'],data['top'],data['ignored'])
    return dict(vendor_ignored_counts={'hps_io_alias':72,'hps_ddr_internal':2},alias_ports=len(aliases),
                hps_aliases=aliases,unconstrained=unconstrained_report(data['unconstrained'],aliases),
                mtbf=mtbf_report(data['endpoints'],{s:data['mtbf_'+s] for s in CORNERS}),
                physical_access_allowed=False,vendor_timing_qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('fit','kit','details','detailkit'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(audit_inputs(load_inputs(a.fit,a.kit,a.details,a.detailkit)),indent=2,sort_keys=True))

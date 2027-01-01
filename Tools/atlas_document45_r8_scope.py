#!/usr/bin/env python3
"""Independent comparison for the exact R7 -> R8 placement experiment.
No board I/O, assembler, programmer or external timing waiver.
"""
import argparse,csv,io,json,re
from pathlib import Path
from review_atlas_afsm_fit_evidence import require
from review_atlas_document45_hid_fit import kit_rows
from review_atlas_document45_r7_coverage import archive,review,CORNERS
from atlas_document45_r7_hps_io_audit import audit_inputs,VENDOR

def normal(reg):
    # Strip only exact Quartus duplicate suffixes, never instance/bit indices.
    return re.sub(r'~DUPLICATE(?:_\d+)?(?=\||$)','',reg)
def tsv(a,name):return list(csv.DictReader(io.StringIO(a[name].decode()),delimiter='\t'))
def scope(a):
    rows=tsv(a,'reset_path_pairs.tsv')
    raw=[r for r in rows if r['domain']=='sys' and r['kind']=='removal' and r['count']!='0']
    logical={(r['corner'],r['register'],normal(r['from']),normal(r['to'])) for r in raw}
    e=tsv(a,'constraint_endpoints.tsv')
    bundle={(r['group'],r['role'],normal(r['register'])) for r in e if r['kind']=='bundle'}
    require(all(sum(k[0]==corner for k in logical)==118 for corner in CORNERS),'lost reset logical pair')
    require(len(bundle)==2648,'changed normalized bundle inventory')
    return len(raw),logical,bundle
def compare_scope(r7,r8):
    n7,a7,b7=scope(r7);n8,a8,b8=scope(r8)
    require(n7==480 and n8==472 and a7==a8 and b7==b8,'R8 changed logical CDC scope')
    return dict(reset_raw_r7=n7,reset_raw_r8=n8,reset_logical_pairs=len(a8),bundle_logical_endpoints=len(b8))
def inspect(r7fit,r7kit,r7details,r7cover,r8fit,r8kit,r8details,r8cover):
    old=review(r7fit,r7kit,r7details,r7cover)
    new=review(r8fit,r8kit,r8details,r8cover,variant='r8')
    require(old['failed_reports']==['max_skew_slow_cold','max_skew_slow_hot'] and new['audited_timing_scope_pass'] and not new['physical_access_allowed'],'unexpected exact R7/R8 timing results')
    a=archive(r7details);b=archive(r8details);result=compare_scope(a,b)
    rows,_=kit_rows(r8kit)
    vendor=[v for k,v in rows.items() if k.endswith('/'+VENDOR)];require(len(vendor)==1,'vendor SDC inventory')
    data={'vendor':vendor[0],'top':rows['rtl/atlas_file_document_continuity_board_top.sv'],'ignored':b['ignored_sdc.rpt'],'unconstrained':b['unconstrained.rpt'],'endpoints':b['constraint_endpoints.tsv'],**{'mtbf_'+s:b['mtbf_'+s+'.rpt'] for s in CORNERS}}
    return dict(result,internal_timing_scope_pass=True,fpga_io=audit_inputs(data),physical_access_allowed=False,boot_qualified=False,provider_qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('r7fit','r7kit','r7details','r7cover','r8fit','r8kit','r8details','r8cover'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(inspect(*vars(a).values()),indent=2,sort_keys=True))

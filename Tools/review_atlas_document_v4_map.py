#!/usr/bin/env python3
"""Read only exact delivered v4 Map evidence; no vendor source execution."""
import argparse,hashlib,json,re,tarfile,zipfile,stat
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_map import NAME,NAME_R2,NAME_R3,NAME_R4,NAME_R5,NAME_R6,NAME_R7,NAME_R8,REV,TOP
from review_atlas_afsm_map_evidence import field,number,FIELDS
from collect_atlas_document_qts_bsp import HANDOFF_FILES
REQ={'SOURCE-SHA256SUMS','QSYS-SHA256SUMS','map-review.json','map.log','map.exit-code',
     'post-source-check.log','post-source-check.exit-code','post-qsys-check.log','post-qsys-check.exit-code'}
OPT={REV+'.map.summary',REV+'.map.rpt',*('handoff/'+n for n in HANDOFF_FILES)}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def get_evidence(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32_000_000,'invalid evidence')
    out={};total=0
    with tarfile.open(path,'r|gz') as t:
        for i,m in enumerate(t):
            require(i<24,'too many members')
            name=PurePosixPath(m.name)
            require(not name.is_absolute() and '..' not in name.parts and not m.issym() and not m.islnk(),'unsafe archive path/type')
            n=name.as_posix()
            if m.isdir():require(n in ('.','handoff'),'unexpected directory');continue
            require(m.isfile() and n in REQ|OPT and n not in out,'unexpected/duplicate member')
            require(0<=m.size<=32_000_000,'invalid member size');total+=m.size
            require(total<=64_000_000,'expanded evidence bound')
            f=t.extractfile(m);require(f is not None,'missing payload')
            with f:b=f.read(m.size+1)
            require(len(b)==m.size,'truncated payload');out[n]=b
    require(REQ<=set(out),'incomplete mandatory evidence');return out
def manifest(raw):
    rows={}
    for line in raw.decode('utf-8').splitlines():
        h,n=line.split('  ',1);p=PurePosixPath(n)
        require(re.fullmatch(r'[0-9a-f]{64}',h) and not p.is_absolute() and '..' not in p.parts and n==p.as_posix() and n not in rows,'invalid manifest')
        rows[n]=h
    require(rows,'empty manifest');return rows
def kit_data(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=4_000_000,'invalid source kit')
    with zipfile.ZipFile(path) as z:
        names=z.namelist();roots={PurePosixPath(n).parts[0] for n in names};require(len(roots)==1 and roots<={NAME,NAME_R2,NAME_R3,NAME_R4,NAME_R5,NAME_R6,NAME_R7,NAME_R8},'bad kit root');name=next(iter(roots))
        require(len(names)==len(set(names)) and all(n.startswith(name+'/') for n in names),'bad kit paths')
        data={n[len(name)+1:]:z.read(n) for n in names}
    expected=manifest(data['SOURCE-SHA256SUMS'])
    require(set(expected)==set(data)-{'SOURCE-SHA256SUMS'} and all(sha(data[n])==h for n,h in expected.items()),'kit source hashes differ')
    return {n:data[n] for n in ('SOURCE-SHA256SUMS','QSYS-SHA256SUMS','map-review.json')}
def code(raw):
    t=raw.decode('ascii').strip();require(re.fullmatch(r'(?:0|[1-9][0-9]{0,2})',t) and int(t)<=255,'invalid exit code')
    return int(t)
def post_ok(rows,kind,manifest_name):
    rc=code(rows['post-'+kind+'-check.exit-code']);log=rows['post-'+kind+'-check.log'].decode('utf-8')
    wanted=manifest(rows[manifest_name])
    if rc!=0:return False
    lines=log.splitlines()
    require(len(lines)==len(wanted) and set(lines)=={n+': OK' for n in wanted},'post check log does not match exact manifest '+kind)
    return True
def retention(report,log):
    # Actual Map can report 0 errors while constant propagation removes
    # the complete CPU/loader. Require the exact 90,112-word overlay
    # and nonempty CPU/ATB2 register populations before a fit candidate.
    details={}
    marks={'|atlas_instruction_overlay:instruction_overlay_candidate.store|':'overlay',
           '|hack_cpu:cpu_inst|':'cpu','|atlas_overlay_register_bridge_v2:bridge|':'bridge'}
    for l in report.splitlines():
        if not l.startswith(';'):continue
        row=[x.strip() for x in l.split(';')]
        if len(row)<7 or row[1] not in marks:continue
        name=marks[row[1]]
        # Only the actual resource entity table has these numeric columns.
        regs=re.fullmatch(r'([0-9,]+)\s*\([0-9,]+\)',row[3])
        mem=re.fullmatch(r'[0-9,]+',row[4])
        if not regs or not mem:continue
        require(name not in details,'ambiguous actual retention entity')
        details[name]={'registers':int(regs[1].replace(',','')),'memory_bits':int(row[4].replace(',',''))}
    warnings=re.findall(r'^\s*Critical Warning \(18010\):',log,re.M)
    ignored=bool(re.search(r'^Critical Warning \(18061\):',log,re.M))
    retained=(not warnings and not ignored and details.get('overlay',{}).get('memory_bits',0)>=90112*16 and
        details.get('cpu',{}).get('registers',0)>0 and details.get('bridge',{}).get('registers',0)>0)
    return {'structural_retention_ok':bool(retained),'powerup_level_warnings':len(warnings),'ignored_powerup_level':ignored,'retention_entities':details}
def review(archive,kit):
    rows=get_evidence(archive)
    for n,b in kit_data(kit).items():require(rows[n]==b,'evidence differs from delivered '+n)
    meta=json.loads(rows['map-review.json'])
    require(meta['map_only'] is True and meta['fit_allowed'] is False and meta['physical_access_allowed'] is False and meta['top']==TOP and meta['revision']==REV,'invalid review scope')
    source=post_ok(rows,'source','SOURCE-SHA256SUMS');qsys=post_ok(rows,'qsys','QSYS-SHA256SUMS')
    exit_code=code(rows['map.exit-code'])
    log=rows['map.log'].decode('utf-8')
    matches=re.findall(r'^(Info|Error): Quartus Prime Analysis & Synthesis was (successful|unsuccessful)\.\s*(\d+) errors?,\s*(\d+) warnings?\s*$',log,re.M)
    require(len(matches)<=1,'ambiguous final Map result')
    errors=warnings=None;codes=[int(x) for x in re.findall(r'^Error \((\d+)\):',log,re.M)]
    if matches:
        kind,word,err,warn=matches[0];errors=int(err);warnings=int(warn)
        require((word=='successful')==(exit_code==0) and (kind=='Info')==(exit_code==0) and (errors==0)==(exit_code==0) and len(codes)<=errors,'Map log/exit mismatch')
    summary_key=REV+'.map.summary';report_key=REV+'.map.rpt';estimates={}
    if summary_key in rows:
        summary=rows[summary_key].decode('utf-8')
        status=field(summary,'Analysis & Synthesis Status')
        require(status.startswith(('Successful','Failed')) and status.startswith('Successful')==(exit_code==0),'Map summary/exit mismatch')
        require(field(summary,'Quartus Prime Version').startswith('25.1std.') and field(summary,'Revision Name')==REV and field(summary,'Top-level Entity Name')==TOP and field(summary,'Family')=='Cyclone V','wrong actual Map profile')
        if exit_code==0:estimates={k:number(field(summary,v)) for k,v in FIELDS.items()}
    if report_key in rows:require(rows[report_key].decode('utf-8').startswith('Analysis & Synthesis report'),'unexpected Map report')
    success=bool(exit_code==0 and matches and summary_key in rows and report_key in rows and source and qsys)
    structural=retention(rows.get(report_key,b'').decode('utf-8'),log)
    return {**structural,'fit_candidate':bool(success and structural['structural_retention_ok']),'status':'document_v4_map_evidence_only','map_success':success,'map_exit_code':exit_code,
            'source_integrity_ok':source,'qsys_integrity_ok':qsys,'error_count':errors,'warning_count':warnings,
            'error_codes':sorted(set(codes)),'resource_estimates':estimates if success else {},
            'handoff_files':sorted(n for n in rows if n.startswith('handoff/')),
            'source_manifest_sha256':sha(rows['SOURCE-SHA256SUMS']),'qsys_manifest_sha256':sha(rows['QSYS-SHA256SUMS']),
            'fit_passed':False,'timing_passed':False,'boot_qualified':False,'physical_access_allowed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit),sort_keys=True,indent=2))

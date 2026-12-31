#!/usr/bin/env python3
"""Read-only, bounded QTS/BSP inventory for the exact Atlas16 document v4.
No vendor script, build, programmer, board, storage or network operation.
An archive is private input evidence, NOT a generated-handoff acceptance.
"""
import argparse,hashlib,json,re,stat,sys,zipfile
from pathlib import Path,PurePosixPath

TOP='atlas_file_document_continuity_board_top'
QSYS='atlas_file_document_hps'
QSYS_SHA='60575f549fc9f4bfdf7a017a9b38c02a6bf33849da5b6a7336769774fd7b3c5d'
TOP_SHA='4e76487a79b81c073103dfb43ffddd7ad1d0e4b4fd8b7f2707d6b73f1a045e22'
PROJECT_FILES=(QSYS+'.qsys',QSYS+'.sopcinfo',TOP+'.sv')
BSP_FILES=('settings.bsp','generated/iocsr_config_cyclone5.h','generated/iocsr_config_cyclone5.c',
           'generated/pinmux_config_cyclone5.c','generated/pll_config.h','generated/sdram/sdram_config.h')
HANDOFF_FILES=('sequencer_auto.h','sequencer_defines.h','sequencer_auto_ac_init.c','sequencer_auto_inst_init.c')
MAX_FILE=8*1024*1024
MAX_TOTAL=32*1024*1024
ARCHIVE='Atlas16-Document-QTS-BSP-Evidence.zip'

def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def json_bytes(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def canonical_names():
    return {*('project/'+n for n in PROJECT_FILES),'project/source.qpf','project/source.qsf',
            *('bsp/'+n for n in BSP_FILES),*('handoff/'+n for n in HANDOFF_FILES)}
def simple(value):
    return isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',value) is not None and value not in ('.','..')
def safe_root(root):
    require(root is not None,'root not supplied')
    p=Path(root).absolute()
    require(p.is_dir() and not p.is_symlink(),'not a regular selected directory')
    return p.resolve()
def bounded(root,name):
    rel=PurePosixPath(name)
    require(not rel.is_absolute() and '..' not in rel.parts and name==rel.as_posix(),'invalid relative file')
    p=root
    for part in rel.parts:
        p=p/part
        require(not p.is_symlink(),'symbolic link')
    if not p.exists():raise FileNotFoundError(name)
    require(p.is_file() and p.resolve().is_relative_to(root),'not a regular file')
    require(0<p.stat().st_size<=MAX_FILE,'empty or oversized file')
    with p.open('rb') as f:raw=f.read(MAX_FILE+1)
    require(0<len(raw)<=MAX_FILE,'empty or oversized file')
    return raw
def validate_project(data,revision):
    qsys=data['project/'+QSYS+'.qsys']
    top=data['project/'+TOP+'.sv']
    require(sha(qsys)==QSYS_SHA,'Qsys not exact pinned v4-compatible source')
    require(sha(top)==TOP_SHA,'board top not exact v4 source')
    qpf=data['project/source.qpf'].decode('utf-8-sig',errors='strict')
    qsf=data['project/source.qsf'].decode('utf-8-sig',errors='strict')
    # Treat project settings only as text. No Tcl parsing/execution.
    rev=re.findall(r'^\s*PROJECT_REVISION\s*=\s*["{]?([A-Za-z0-9_.-]+)["}]?\s*$',qpf,re.M)
    require(rev==[revision] and qpf.count('PROJECT_REVISION')==1,'QPF does not identify selected revision')
    top=re.findall(r'^\s*set_global_assignment\s+-name\s+TOP_LEVEL_ENTITY\s+["{]?([A-Za-z0-9_.-]+)["}]?\s*$',qsf,re.M)
    require(top==[TOP] and qsf.count('TOP_LEVEL_ENTITY')==1,'QSF does not identify exact v4 top')

def inventory(data):
    require(set(data)==canonical_names(),'incomplete/noncanonical inventory')
    require(sum(len(b) for b in data.values())<=MAX_TOTAL,'aggregate inventory too large')
    return {n:{'bytes':len(b),'sha256':sha(b)} for n,b in sorted(data.items())}
def manifest(data,project_name,revision):
    require(simple(project_name) and simple(revision),'invalid project or revision')
    validate_project(data,revision)
    inv=inventory(data)
    return {'status':'document_qts_bsp_inventory_only','schema':1,'complete':True,
            'physical_access_allowed':False,'boot_qualified':False,'fitted_hardware_verified':False,
            'generated_handoff_semantics_verified':False,'project_name':project_name,'revision':revision,
            'qsys_source_sha256':QSYS_SHA,'board_shell_sha256':TOP_SHA,
            'files':inv,'inventory_sha256':sha(json_bytes(inv))}
def gather(project,bsp,project_name,revision):
    missing=[];invalid=[];data={}
    if not simple(project_name) or not simple(revision):
        return data,missing,['project/revision must be an unambiguous basename']
    try:pr=safe_root(project)
    except ValueError:pr=None;invalid.append('project root unavailable or not a directory')
    try:br=safe_root(bsp)
    except ValueError:br=None
    def add(root,src,dst):
        if root is None:missing.append(dst);return
        try:data[dst]=bounded(root,src)
        except FileNotFoundError:missing.append(dst)
        except (ValueError,OSError) as exc:invalid.append(dst+': '+str(exc) if isinstance(exc,ValueError) else dst+': read failed')
    nested=False
    if pr is not None:
        flat=any((pr/n).exists() or (pr/n).is_symlink() for n in PROJECT_FILES)
        nested=any((pr/'qsys'/n).exists() or (pr/'qsys'/n).is_symlink() for n in PROJECT_FILES[:2]) or (pr/'rtl'/(TOP+'.sv')).exists()
        if flat and nested:invalid.append('project: ambiguous flat and nested source layouts')
    for n in PROJECT_FILES:
        src=('rtl/' if n==TOP+'.sv' else 'qsys/')+n if nested else n
        add(pr,src,'project/'+n)
    add(pr,project_name+'.qpf','project/source.qpf');add(pr,revision+'.qsf','project/source.qsf')
    for n in BSP_FILES:add(br,n,'bsp/'+n)
    hr=None
    if pr is not None:
        p=pr/'hps_isw_handoff'
        if p.exists() or p.is_symlink():
            if not p.is_dir() or p.is_symlink():invalid.append('handoff: not a real directory')
            else:
                children=list(p.iterdir())
                dirs=[x for x in children if x.is_dir() and not x.is_symlink()]
                if len(dirs)!=1 or any(x.is_symlink() for x in children):
                    invalid.append('handoff: require exactly one non-linked generated HPS directory')
                else:hr=dirs[0]
    for n in HANDOFF_FILES:add(hr,n,'handoff/'+n)
    if sum(len(v) for v in data.values())>MAX_TOTAL:invalid.append('aggregate inventory exceeds bound')
    # Check individual pinned files even if BSP is absent.
    for n,want in (('project/'+QSYS+'.qsys',QSYS_SHA),('project/'+TOP+'.sv',TOP_SHA)):
        if n in data and sha(data[n])!=want:invalid.append(n+': source pin mismatch')
    try:
        if all(n in data for n in ('project/'+QSYS+'.qsys','project/'+TOP+'.sv','project/source.qpf','project/source.qsf')):
            validate_project(data,revision)
    except (ValueError,UnicodeError) as exc:invalid.append(str(exc))
    return data,sorted(set(missing)),sorted(set(invalid))
def inspect(project,bsp,project_name,revision):
    data,missing,invalid=gather(project,bsp,project_name,revision)
    if not missing and not invalid:
        return manifest(data,project_name,revision)|{'missing':[],'invalid':[]}
    return {'status':'incomplete_qts_bsp_inventory','schema':1,'complete':False,
            'physical_access_allowed':False,'boot_qualified':False,'fitted_hardware_verified':False,
            'generated_handoff_semantics_verified':False,'missing':missing,'invalid':invalid,
            'collected_file_count':len(data)}
def collect(project,bsp,project_name,revision,out):
    data,missing,invalid=gather(project,bsp,project_name,revision)
    require(not missing and not invalid,'incomplete or invalid inventory; use --check')
    m=manifest(data,project_name,revision)
    out=Path(out).absolute()
    require(not out.exists() and not out.is_symlink(),'output already exists')
    parent=out.parent.resolve()
    require(parent.is_dir() and all(not (parent/out.name).is_relative_to(safe_root(x)) for x in (project,bsp)),
            'output must be outside both selected roots')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted({**data,'MANIFEST.json':json_bytes(m)}.items()):
            info=zipfile.ZipInfo(n,(2026,12,31,0,0,0));info.create_system=3
            info.external_attr=(stat.S_IFREG|0o600)<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b)
    require(review_archive(out)==m,'archive readback failed')
    return m
def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate JSON key');d[k]=v
    return d
def review_archive(path):
    path=Path(path);require(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX_TOTAL+1024*1024,'invalid archive')
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();names=[x.filename for x in infos]
        require(len(names)==len(set(names)) and set(names)==canonical_names()|{'MANIFEST.json'},'invalid exact archive names')
        require(sum(x.file_size for x in infos)<=MAX_TOTAL+65536,'archive expanded bound')
        data={}
        for i in infos:
            mode=(i.external_attr>>16)&0xffff
            require(stat.S_IFMT(mode) in (0,stat.S_IFREG) and not i.is_dir() and not(i.flag_bits&1),'linked/nonregular/encrypted member')
            require(0<i.file_size<=(65536 if i.filename=='MANIFEST.json' else MAX_FILE),'invalid member size')
            with z.open(i) as f:b=f.read(i.file_size+1)
            require(len(b)==i.file_size,'member size mismatch');data[i.filename]=b
    raw_manifest=data.pop('MANIFEST.json');claimed=json.loads(raw_manifest,object_pairs_hook=no_duplicates)
    require(isinstance(claimed,dict),'manifest type')
    actual=manifest(data,claimed.get('project_name'),claimed.get('revision'))
    require(claimed==actual and raw_manifest==json_bytes(actual),'archive manifest mismatch')
    return actual
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path);p.add_argument('--bsp',type=Path)
    p.add_argument('--project-name');p.add_argument('--revision');p.add_argument('--output',type=Path,default=Path(ARCHIVE))
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--check',action='store_true');mode.add_argument('--collect',action='store_true');mode.add_argument('--review',type=Path)
    a=p.parse_args()
    try:
        if a.review:r=review_archive(a.review)
        elif a.check:r=inspect(a.project,a.bsp,a.project_name,a.revision)
        else:r=collect(a.project,a.bsp,a.project_name,a.revision,a.output)
        print(json.dumps(r,sort_keys=True,indent=2))
        if a.collect:print('Private evidence archive:',a.output.absolute(),file=sys.stderr)
        return 0 if r['complete'] else 2
    except (ValueError,OSError,zipfile.BadZipFile) as exc:
        print('Evidence collection refused:',str(exc),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

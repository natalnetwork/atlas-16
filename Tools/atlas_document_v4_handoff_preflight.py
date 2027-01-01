#!/usr/bin/env python3
"""Bounded generated handoff inventory from an exact already-fitted project.
No vendor tool execution, no build, no raw device operation or boot authorization.
"""
import argparse,hashlib,json,os,re,shutil,stat,zipfile
from pathlib import Path,PurePosixPath
TOP='atlas_file_document_continuity_board_top';QSYS='atlas_file_document_hps';REV='atlas_document_v4_map'
LOCATIONS=('hps_isw_handoff','qsys/hps_isw_handoff')
PIN_NAMES={f'qsys/{QSYS}.qsys',f'qsys/{QSYS}.sopcinfo',f'rtl/{TOP}.sv',REV+'.qpf',REV+'.qsf'}
MAX_FILE=8*1024*1024;MAX_TOTAL=32*1024*1024;MAX_MEMBERS=128
EXT={'.c','.h','.xml','.bin','.tcl','.hiof'}
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(b):return (json.dumps(b,indent=2,sort_keys=True)+'\n').encode()
def safe_rel(n):
 p=PurePosixPath(n);require(not p.is_absolute() and '..' not in p.parts and n==p.as_posix() and len(p.parts)<=6 and all(re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',x) for x in p.parts),'unsafe handoff path');return p
def read_file(root,n):
 rel=safe_rel(n);p=root
 for x in rel.parts:p=p/x;require(not p.is_symlink(),'linked handoff/input')
 require(p.is_file() and 0<p.stat().st_size<=MAX_FILE,'invalid bounded file');b=p.read_bytes();require(0<len(b)<=MAX_FILE,'file bound');return b
def check_gate(g):
 require(g.get('revision')==REV and g.get('physical_access_allowed') is False and g.get('fit_success') is True,'not a fitted R2 evidence gate')
 p=g.get('pins');require(isinstance(p,dict) and set(p)==PIN_NAMES and all(isinstance(v,str) and re.fullmatch(r'[0-9a-f]{64}',v) for v in p.values()),'invalid exact source pins')
def make_manifest(data,gate,location,tool_present,omitted):
 return {'schema':1,'status':'handoff_inventory_only','gate_sha256':sha(canonical(gate)),'handoff_location':location,'bsp_tool_found':tool_present,'omitted_non_handoff_files':omitted,'handoff_files':{n:{'size':len(b),'sha256':sha(b)} for n,b in sorted(data.items())},'boot_qualified':False,'physical_access_allowed':False,'bsp_generated':False}
def collect(project,gate,out,tool_present=None):
 check_gate(gate);project=Path(project).absolute();require(project.is_dir() and not project.is_symlink(),'not a regular project directory');project=project.resolve()
 for n,h in gate['pins'].items():require(sha(read_file(project,n))==h,'fitted source pin drift '+n)
 present=[]
 for n in LOCATIONS:
  p=project/n
  if p.exists() or p.is_symlink():
   require(not any((project.joinpath(*PurePosixPath(n).parts[:i])).is_symlink() for i in range(1,len(PurePosixPath(n).parts)+1)) and p.is_dir(),'linked/non-directory handoff location');present.append(n)
 require(len(present)<=1,'ambiguous handoff location');site=present[0] if present else None;data={};omitted=0;total=0;count=0
 if site:
  root=project/site
  for path,dirs,files in os.walk(root,followlinks=False):
   p=Path(path);require(len(p.relative_to(root).parts)<=3,'handoff directory depth')
   for name in sorted(dirs+files):
    count+=1;require(count<=MAX_MEMBERS,'handoff entry count bound');require(not (p/name).is_symlink(),'linked handoff input')
   for name in sorted(files):
    f=p/name;rel=f.relative_to(root).as_posix();safe_rel(rel)
    require(f.is_file(),'nonregular handoff file')
    if f.suffix.lower() not in EXT:omitted+=1;continue
    b=read_file(root,rel);total+=len(b);require(total<=MAX_TOTAL,'handoff byte bound');data['handoff/'+rel]=b
 tool=bool(shutil.which('bsp-create-settings')) if tool_present is None else bool(tool_present)
 r=make_manifest(data,gate,site,tool,omitted);out=Path(out).absolute();require(not out.exists() and not out.is_symlink() and out.parent.is_dir() and not out.resolve().is_relative_to(project),'output must be new and outside project')
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted({**data,'MANIFEST.json':canonical(r)}.items()):
   zi=zipfile.ZipInfo(n,(2026,12,31,0,0,0));zi.create_system=3;zi.external_attr=(stat.S_IFREG|0o600)<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 require(review(out,gate)==r,'archive readback mismatch');return r
def review(out,gate):
 check_gate(gate);out=Path(out);require(out.is_file() and not out.is_symlink() and out.stat().st_size<=MAX_TOTAL+MAX_FILE,'invalid archive')
 data={};total=0
 with zipfile.ZipFile(out) as z:
  infos=z.infolist();require(1<=len(infos)<=MAX_MEMBERS+1 and len({i.filename for i in infos})==len(infos),'invalid archive entries')
  for i in infos:
   n=i.filename;safe_rel(n);require(stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) and not i.is_dir() and not(i.flag_bits&1),'invalid archive entry type')
   require(n=='MANIFEST.json' or n.startswith('handoff/') and Path(n).suffix.lower() in EXT,'unexpected archive entry')
   require(0<i.file_size<=MAX_FILE,'entry bound');total+=i.file_size;require(total<=MAX_TOTAL+MAX_FILE,'archive expanded bound');data[n]=z.read(i)
 require('MANIFEST.json' in data,'missing manifest');raw=data.pop('MANIFEST.json');r=json.loads(raw);site=r.get('handoff_location');tool=r.get('bsp_tool_found');omitted=r.get('omitted_non_handoff_files')
 require(site in (*LOCATIONS,None) and isinstance(tool,bool) and type(omitted)==int and 0<=omitted<=MAX_MEMBERS and (site is not None or not data and not omitted),'invalid manifest fields')
 expected=make_manifest(data,gate,site,tool,omitted);require(r==expected and raw==canonical(r),'exact manifest mismatch');return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('gate',type=Path);p.add_argument('project',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(collect(a.project,json.loads(a.gate.read_text()),a.output),indent=2,sort_keys=True))

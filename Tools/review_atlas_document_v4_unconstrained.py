#!/usr/bin/env python3
"""Read-only inventory of actual TimeQuest unconstrained I/O paths.
Counts are not waivers or proof that the remaining I/O is safe.
"""
import argparse,collections,json,re
from pathlib import Path
from review_atlas_document_v4_timing import read_archive,review as timing_review
from review_atlas_document_v4_map import require
PROPERTIES={'Illegal Clocks','Unconstrained Clocks','Unconstrained Input Ports','Unconstrained Output Ports','Unconstrained Input Port Paths','Unconstrained Output Port Paths'}
HEADERS={'Unconstrained Input Ports':('Input Port','Comment'),'Unconstrained Output Ports':('Output Port','Comment'),'Unconstrained Input Port Paths':('From','To','To Clocks'),'Unconstrained Output Port Paths':('From','To','From Clocks')}

def cols(line):return tuple(x.strip() for x in line.split(';')[1:-1]) if line.startswith(';') else ()
def parse(report):
 require(isinstance(report,str) and 0<len(report)<40_000_000,'invalid UCP report size')
 props={};clock_rows=[];sections={};analysis=None;table=None;header=False;clock=False
 for line in report.splitlines():
  if not line.startswith(';'):continue
  c=cols(line)
  if len(c)==3 and c[0] in PROPERTIES and analysis is None:
   require(c[0] not in props and all(re.fullmatch(r'\d+',v) for v in c[1:]),'duplicate/bad summary property');props[c[0]]=(int(c[1]),int(c[2]));continue
  if c==('Clock Status Summary',):require(not clock,'duplicate clock table');clock=True;continue
  if c in (('Setup Analysis',),('Hold Analysis',)):
   analysis=c[0].split()[0].lower();require(analysis not in sections,'duplicate analysis');sections[analysis]={};table=None;clock=False;continue
  if clock:
   if c==('Target','Clock','Type','Status'):continue
   require(len(c)==4 and c[0] and c[3] in ('Constrained','Unconstrained','Illegal'),'invalid clock row');clock_rows.append(c);continue
  if analysis is None:continue
  if len(c)==1 and c[0] in HEADERS:
   table=c[0];require(table not in sections[analysis],'duplicate UCP table');sections[analysis][table]=[];header=False;continue
  require(table is not None,'orphan UCP row')
  if not header:require(c==HEADERS[table],'UCP table header mismatch');header=True;continue
  require(len(c)==len(HEADERS[table]) and c[0] and c[1],'invalid UCP row');sections[analysis][table].append(c)
 require(set(props)==PROPERTIES and len(set(clock_rows))==len(clock_rows) and set(sections)=={'setup','hold'},'incomplete/duplicate report')
 clocks=sorted(r[0] for r in clock_rows if r[3]=='Unconstrained');illegal=[r for r in clock_rows if r[3]=='Illegal'];require(len(clocks)==props['Unconstrained Clocks'][0]==props['Unconstrained Clocks'][1] and len(illegal)==props['Illegal Clocks'][0]==props['Illegal Clocks'][1],'clock summary mismatch')
 result={'unconstrained_clock_targets':clocks,'illegal_clock_count':len(illegal),'physical_access_allowed':False,'timing_exception_allowed':False}
 for i,kind in enumerate(('setup','hold')):
  rows=sections[kind];require(set(rows)==set(HEADERS),'missing UCP table')
  for n,data in rows.items():require(len(data)==len(set(data))==props[n][i],'UCP count/duplicate mismatch '+kind+' '+n)
  ip={r[0] for r in rows['Unconstrained Input Ports']};op={r[0] for r in rows['Unconstrained Output Ports']}
  require(len(ip)==props['Unconstrained Input Ports'][i] and len(op)==props['Unconstrained Output Ports'][i],'duplicate port names')
  ins=collections.Counter(r[0] for r in rows['Unconstrained Input Port Paths']);outs=collections.Counter(r[1] for r in rows['Unconstrained Output Port Paths'])
  require(set(ins)<=ip and set(outs)<=op,'unknown UCP endpoint port')
  count=sum(ins.values());keys=[r for r in rows['Unconstrained Input Port Paths'] if r[0]=='KEY[0]']
  result[kind]={'input_path_count':count,'output_path_count':sum(outs.values()),'input_port_count':len(ip),'output_port_count':len(op),
                'input_path_sources':dict(sorted(ins.items())),'output_path_targets':dict(sorted(outs.items())),
                'key0_path_fraction':len(keys)/count if count else 0,'key0_destination_sample':[r[1] for r in keys[:6]]}
 return result

def review(archive,kit):
 timing=timing_review(archive,kit);require(timing['integrity_ok'] and timing['reports_complete'],'unverified/incomplete timing evidence')
 return parse(read_archive(archive)['unconstrained.rpt'].decode('utf-8'))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();print(json.dumps(review(a.archive,a.kit),sort_keys=True,indent=2))

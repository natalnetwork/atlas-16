#!/usr/bin/env python3
"""Actual 8-page instruction overlay + CPU + protected bank CRC opt-in.

Real linked native gate with independently constructed owner/metadata
fixture, not the physical board top or a host-issued grant.
"""
import argparse,json,re,struct
from pathlib import Path
from atlas_dos_native_check import build
from package_atlas_dir_glob import profile_source
from atlas_instruction_image import sha
from test_atlas_dos_owner_publish_rtl import simulate,mutations
from test_atlas_codesign_crc import ROOT

ROWS=[(0,1,1,1,2),(0,5,0,2,1),(0,256,2,65535,2)]+[(k,0 if k==17 else 5,1,7,2) for k in range(1,18)]+[(18,5,3,7,2),(19,5,1,7,2),(20,5,2,7,1)]
OPTS=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True)
BASE='c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40'
CANDIDATE='ccae78cc36705a778da85158f401cd6117ec0eab02001a50181b378672dbf2cf'
def main(args):
    tool=args.iverilog_root.resolve()
    src=profile_source(args.font,True)
    base,_,bl,br,_=build(src,**OPTS)
    candidate,_,cl,cr,_=build(src,**OPTS,crc_candidate=True)
    assert sha(base)==BASE and sha(candidate)==CANDIDATE
    assert br['common_linked_words']==cr['common_linked_words'] and br['gate_count']==cr['gate_count']
    assert cr['page3_words']-br['page3_words']==cr['page4_words']-br['page4_words']==114
    # Earlier pages and common code are otherwise exact, except five
    # audited generated gate target address literals (same label).
    old_words=struct.unpack('<90112H',base);new_words=struct.unpack('<90112H',candidate)
    gate_names={23488:'COLD_PAGE_ENTRY',23552:'DOS1D_APP_CHECK',23568:'DOS1D_FROM_WIDE_CHECK',
                23616:'DOS1D_RECHECK_CHECK',23808:'GFX_REUSE_PAGE_ENTRY'}
    assert {i for i in range(49152) if old_words[i]!=new_words[i]}==set(gate_names)
    for i,name in gate_names.items():assert old_words[i]==bl[name][1] and new_words[i]==cl[name][1]
    if args.mutations:mutations(candidate,cl,tool,crc_observe=True,crc_present=True);return
    profiles=[('baseline',False,False,0,ROWS),('absent',True,False,0,ROWS),
             ('enabled',True,True,0,ROWS),('stuck_busy',True,True,1,[ROWS[0],ROWS[1]]),
             ('wrong_count',True,True,3,[ROWS[0],ROWS[1]]),('result_status_fault',True,True,4,[ROWS[0],ROWS[1]]),
             ('silent_wrong_result',True,True,2,[(21,5,1,7,2)])]
    if args.profile is not None:profiles=[p for p in profiles if p[0]==args.profile]
    if args.smoke:profiles=[(name,obs,pres,fault,rows[:1]) for name,obs,pres,fault,rows in profiles]
    report={'schema':'atlas-crc32-owner-rtl-v1','boundary':'actual synchronous CPU, eight-page store, protected-bank transport and checked private owner/metadata fixture; not actual host-issued grant, physical top or ROM release','baseline_sha256':BASE,'candidate_sha256':CANDIDATE,'baseline_layout':br,'candidate_layout':cr,'profiles':[]}
    for name,obs,pres,fault,rows in profiles:
        p=simulate(candidate if obs else base,cl if obs else bl,rows,tool,crc_observe=obs,crc_present=pres,crc_fault=fault)
        if p.returncode:raise RuntimeError(name+'\n'+p.stdout[-8000:]+p.stderr[-8000:])
        m=re.search(r'PASS DOS1f4b2b owner gate (\d+) cases, (\d+) positive, (\d+) checks, (\d+) retires, (\d+) reads, (\d+) IRQs, (\d+) cold selector requests',p.stdout);assert m
        summary=dict(zip('cases positive checks retires reads irqEntries coldSelectorRequests'.split(),map(int,m.groups())))
        owner=[list(map(int,l.split()[1:])) for l in p.stdout.splitlines() if l.startswith('OWNER ')]
        trace=[list(map(int,l.split()[1:])) for l in p.stdout.splitlines() if l.startswith('CRCOWNER ')]
        assert len(rows)==len(owner)==summary['cases'] and len(trace)==(len(rows) if obs else 0)
        report['profiles'].append({'name':name,'inputs':rows,'summary':summary,'owner_rows':owner,'crc_rows':trace})
        print(name,m[0],flush=True)
    if not args.smoke and args.profile is None:
        a,b,c=report['profiles'][:3]
        for x,y,z in zip(a['owner_rows'],b['owner_rows'],c['owner_rows']):
            # Same branch outcomes, protected reads and bank/owner path.
            assert x[:2]==y[:2]==z[:2] and x[4:]==y[4:]==z[4:]
            if x[4]>0:assert z[2]<x[2] and z[3]<x[3],(x,y,z)
        assert a['summary']['positive']==b['summary']['positive']==c['summary']['positive']
        assert a['summary']['irqEntries']==b['summary']['irqEntries']==c['summary']['irqEntries']
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--profile',choices=('baseline','absent','enabled','stuck_busy','wrong_count','result_status_fault','silent_wrong_result'));p.add_argument('--smoke',action='store_true');p.add_argument('--mutations',action='store_true');main(p.parse_args())

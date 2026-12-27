#!/usr/bin/env python3
"""Strict synthetic DDR-service margin characterization (720x480/Q32).

Every profile executes the unchanged full frame/data/PCM/sprite acceptance
gate. A known pixel or PCM deadline failure is a measurement, not a passing
test. An unexplained simulation/compilation failure stays an error.
No physical HPS service bound can be inferred from this periodic fixture.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
BASE_PROFILES=((0,0),(4,2),(6,2),(8,2),(9,2),(10,2),(11,2),(12,2),(16,2),(20,2),(32,2),(4,4),(4,6))

FRAME=re.compile(r"^DDR FRAME (\d+) mode=(\d+) hits=(\d+) misses=(\d+) video_requests=(\d+) video_responses=(\d+) competitors=(\d+)/(\d+) cycles=(\d+) native_reads=(\d+) model_checks=(\d+) delay=(\d+)$",re.M)
SERVICE=re.compile(r"^SERVICE FRAME (\d+) delay=(\d+) wait_window=(\d+) latency_min=(\d+) latency_max=(\d+) wait_max=(\d+) wait_total=(\d+) native_responses=(\d+) pcm_checks=(\d+) sprite_miss=(\d+)$",re.M)
PASS=re.compile(r"^PASS 720x480 DDR \+ PCM \+ SPRITES Q=(\d+) raster_checks=(\d+) pixels=(\d+) model_checks=(\d+) audio_beats=(\d+) samples=(\d+)/(\d+)/(\d+)/(\d+) audio_checks=(\d+)$",re.M)
FATAL=re.compile(r"^FATAL: .*?: (.*)$",re.M)
FRAME_FIELDS=("frame","mode","hits","misses","requests","responses","competitor1","competitor2","cycles","native_reads","model_checks","delay")
SERVICE_FIELDS=("frame","delay","wait_window","latency_min","latency_max","wait_max","wait_total","native_responses","pcm_checks","sprite_miss")

ALIGN=re.compile(r"^ALIGN FRAME (\d+) align=(\d+) actual=(\d+) expected=(\d+)$",re.M)

def classify(log,exitcode,delay,wait,align=None):
    frames=[dict(zip(FRAME_FIELDS,map(int,m.groups()))) for m in FRAME.finditer(log)]
    service=[dict(zip(SERVICE_FIELDS,map(int,m.groups()))) for m in SERVICE.finditer(log)]
    passes=list(PASS.finditer(log));fatal=FATAL.findall(log)
    fatal_lines=re.findall(r"^FATAL:.*$",log,re.M)
    if len(fatal_lines)!=len(fatal):fatal=fatal_lines
    result={"delay":delay,"wait_window":wait,"exitcode":exitcode,"verdict":"UNEXPECTED_FAILURE",
            "frames":frames,"service":service,"failure":fatal[0] if len(fatal)==1 else None}
    if (len(frames)!=len(service) or len(frames)>4 or any(
        f['frame']!=i or s['frame']!=i or f['delay']!=delay or s['delay']!=delay or s['wait_window']!=wait or
        f['mode']!=int(i in (2,3)) or f['hits']+f['misses']!=(345600 if f['mode'] else 131072) or
        not delay+2<=s['latency_min']<=s['latency_max']<=delay+8 or not 0<=s['wait_max']<=wait or
        f['native_reads']!=f['model_checks'] or not 0<=f['native_reads']-s['native_responses']<=1 or s['sprite_miss'] not in (0,1)
        for i,(f,s) in enumerate(zip(frames,service),1))):
        return result
    alignment=[dict(zip(("frame","align","actual","expected"),map(int,m.groups()))) for m in ALIGN.finditer(log)]
    if align is not None:
        result['alignment']=alignment
        if len(alignment)!=len(frames) or any(a['frame']!=i or a['align']!=int(align) for i,a in enumerate(alignment,1)):
            return result
        if exitcode==0 and any(a['actual']!=a['expected'] or a['actual']!=((11040 if align else 13680) if f['mode'] else 512) for a,f in zip(alignment,frames)):
            return result
    if exitcode==0 and len(passes)==1 and not fatal and len(frames)==4:
        q,raster,pixels,model,beats,*samples,checks=map(int,passes[0].groups())
        if (q==32 and raster>6_000_000 and pixels==953344 and model==frames[-1]['model_checks'] and model>1000 and beats>5000 and
            all(x>3000 for x in samples) and checks==sum(samples) and all(
            f['misses']==0 and f['requests']==(5760 if f['mode'] else 256) and
            f['responses']==(172800 if f['mode'] else 8192) and
            (f['frame']!=3 or min(f['competitor1'],f['competitor2'])>0) and
            s['sprite_miss']==0 for f,s in zip(frames,service))):
            result['verdict']='PASS';result['samples']=samples;result['audio_checks']=checks
    elif exitcode!=0 and not passes and len(fatal)==1:
        if frames and frames[-1]['misses']>0 and fatal[0].startswith(("required miss-free frame","stressed color must be miss-free and both competitors served")):
            result['verdict']='VIDEO_DEADLINE'
        elif fatal[0].startswith("PCM underrun/fault under competing load"):
            result['verdict']='PCM_DEADLINE'
    return result

def profile(value):
    try:
        d,w=map(int,value.split(':'))
        if not 0<=d<=128 or not 0<=w<=6:raise ValueError
        return d,w
    except ValueError as e:raise argparse.ArgumentTypeError("profile must be DELAY:WAIT (0..128:0..6)") from e

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('log_dir',type=Path)
    p.add_argument('--profile',type=profile,action='append',help='repeat to select service profiles; default thirteen-profile matrix')
    p.add_argument('--run',action='store_true',help='run simulations, never overwrite existing evidence')
    p.add_argument('--align-native',action='store_true',help='opt-in aligned Q32 experiment; separate directory')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--json',type=Path)
    args=p.parse_args()
    profiles=args.profile or BASE_PROFILES
    if not 1<=args.jobs<=8 or len(set(profiles))!=len(profiles):p.error("invalid jobs or duplicate profiles")
    args.log_dir.mkdir(parents=True,exist_ok=True)
    def paths(d,w):
        stem=args.log_dir/f'd{d}-w{w}'
        return stem.with_suffix('.log'),stem.with_suffix('.exit')
    def run(pr):
        d,w=pr;log,code=paths(d,w)
        with log.open('x') as f:
            result=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_ddr_load.py'),'--wide','--quantum','32','--read-delay',str(d),'--wait-cycles',str(w),*(['--align-native'] if args.align_native else [])],stdout=f,stderr=subprocess.STDOUT)
        with code.open('x') as f:f.write(f'{result.returncode}\n')
    if args.run:
        if any(x.exists() for d,w in profiles for x in paths(d,w)):p.error("refusing to overwrite existing evidence")
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:list(pool.map(run,profiles))
    results=[]
    print('delay  wait   verdict              idle hits/misses    stress hits/misses    native response (cycles)')
    for d,w in profiles:
        log,code=paths(d,w)
        r=classify(log.read_text(),int(code.read_text()),d,w,True if args.align_native else None)
        results.append(r)
        idle=next((f for f in r['frames'] if f['frame']==2),None)
        stress=next((f for f in r['frames'] if f['frame']==3),None)
        frame=r['service'][-1] if r['service'] else None
        fmt=lambda f: str(f['hits'])+'/'+str(f['misses']) if f else 'not reached'
        print(f"{d:5} {w:5}   {r['verdict']:20} {fmt(idle):19} {fmt(stress):21} {str(frame['latency_min'])+'..'+str(frame['latency_max']) if frame else 'not reported'}")
        if r['failure']:print('       '+r['failure'])
    if args.json:
        with args.json.open('x') as f:json.dump(results,f,indent=2)
    if any(r['verdict']=='UNEXPECTED_FAILURE' for r in results):
        sys.exit("UNEXPECTED_FAILURE: inspect raw evidence; do not classify as a service bound")
if __name__=='__main__':main()

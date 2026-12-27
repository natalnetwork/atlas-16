#!/usr/bin/env python3
"""Measure line-start deadlines on the existing DDR guard without changing video RTL."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
FIELDS="profile D W load rows ontime complete missed slack_min late_max video_req video_words video_native blit_done blit_writes blit_irq cpu_reads sprite_words pcm_checks latency_min latency_max cycles".split()
LINE=re.compile(r"^LINE BUDGET profile=(\d+) D=(\d+) W=(\d+) load=(\d+) rows=(\d+) ontime=(\d+) complete=(\d+) missed=(\d+) slack_min=(-?\d+) late_max=(\d+) video_req=(\d+) video_words=(\d+) video_native=(\d+) blit_done=(\d+) blit_writes=(\d+) blit_irq=(\d+) cpu_reads=(\d+) sprite_words=(\d+) pcm_checks=(\d+) latency=(\d+)\.\.(\d+) cycles=(\d+)$",re.M)
DEFAULT=((48,4,2,2),(48,14,2,2),(60,0,2,0),(60,4,2,0),(60,4,2,1),(60,4,2,2),(60,14,2,0),(30,4,2,2),(30,14,2,2))

def parse_case(value):
    try:
        p,d,w,l=map(int,value.split(':'))
        if p not in (48,54,60,30) or not 0<=d<=128 or not 0<=w<=6 or l not in (0,1,2):raise ValueError
        return p,d,w,l
    except ValueError as e:raise argparse.ArgumentTypeError('case PROFILE:DELAY:WAIT:LOAD (48/54/60/30; 0..128; 0..6; 0..2)') from e

def classify(log,exitcode,case,prefetch=None,slots=None):
    matches=list(LINE.finditer(log))
    if exitcode or len(matches)!=1 or 'FATAL:' in log:raise ValueError('simulation failed or missing unique result')
    if prefetch is not None and re.findall(r"^LINE BACKEND prefetch=(\d+)$",log,re.M)!=[str(int(prefetch))]:
        raise ValueError('missing or wrong backend identity')
    if slots is not None and re.findall(r"^LINE BUFFER slots=(\d+)$",log,re.M)!=[str(slots)]:
        raise ValueError('missing or wrong logical line-store depth')
    r=dict(zip(FIELDS,map(int,matches[0].groups())))
    p,d,w,l=case
    rows,words,num,blank=(480,360,14300,45) if p==48 else (480,427,10000,30) if p==54 else (720,640,10000 if p==60 else 20000,30)
    out_rows=720 if p==54 else rows
    native_expected=sum(((row*words)%16+words+15)//16 for row in range(rows))
    commands_expected=sum(((row*words)%16+words+31)//32 for row in range(rows))
    if (tuple(r[k] for k in FIELDS[:4])!=case or r['rows']!=rows or r['missed']!=rows-r['ontime'] or
        not 0<=r['ontime']<=r['complete']<=rows or not r['complete']*words<=r['video_words']<=rows*words or
        r['cycles']!=((out_rows+blank)*num+8)//9 or not d+2<=r['latency_min']<=r['latency_max']<=d+8 or
        not 0<=r['blit_done']<=r['blit_writes']<=172800 or
        (l and (r['blit_done']==0 or r['pcm_checks']<1000)) or (l==2 and (r['cpu_reads']==0 or r['sprite_words']!=2048)) or
        (l==0 and any(r[k] for k in ('blit_done','blit_writes','cpu_reads','sprite_words','pcm_checks')))):
        raise ValueError('inconsistent result')
    if r['ontime']==rows and (r['complete']!=rows or r['slack_min']<0 or r['late_max'] or
        r['video_req']!=commands_expected or r['video_words']!=rows*words or r['video_native']!=native_expected):
        raise ValueError('passing profile lacks full exact traffic')
    if prefetch is not None:r['prefetch']=bool(prefetch)
    if slots is not None:r['slots']=slots
    r['verdict']='LINE_PASS' if not r['missed'] else 'LINE_DEADLINE'
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('outdir',type=Path);p.add_argument('--case',action='append',type=parse_case)
    p.add_argument('--slots',type=int,choices=(2,3),default=2,help='logical line-store capacity in scheduler fixture')
    p.add_argument('--prefetch',action='store_true',help='experimental two-line native read FIFO; no board RTL change')
    p.add_argument('--jobs',type=int,default=4);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    a=p.parse_args();cases=a.case or DEFAULT
    if not 1<=a.jobs<=8 or len(set(cases))!=len(cases):p.error('invalid jobs or repeated cases')
    a.outdir.mkdir(parents=True,exist_ok=False)
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    name='tb_ddr_video_line_budget'
    sources=[hw/x for x in ('atlas_mem_burst_arbiter.sv','atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv','blitter.sv','atlas_dma_word_bridge.sv','sound_chip.sv','atlas_mem_arbiter.sv','atlas_midi_rx.sv','atlas_pcm_voice.sv',f'{name}.sv')]
    if a.prefetch:sources.extend(hw/'experimental'/x for x in ('atlas_hps_ddr_backend_prefetch.sv','atlas_hps_ddr_prefetch_guard.sv'))
    def run(case):
        params=[f'-P{name}.{k}={v}' for k,v in zip(('PROFILE','READ_DELAY','WAIT_CYCLES','LOAD'),case)]
        params.extend((f'-P{name}.PREFETCH={int(a.prefetch)}',f'-P{name}.SLOTS={a.slots}'))
        path=a.outdir/('-'.join(map(str,case))+'.log')
        with tempfile.TemporaryDirectory() as d,path.open('x') as log:
            out=Path(d)/'budget.vvp'
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',name,*params,'-o',str(out),*map(str,sources)],stdout=log,stderr=subprocess.STDOUT)
            if c.returncode==0:c=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],stdout=log,stderr=subprocess.STDOUT)
        path.with_suffix('.exit').write_text(str(c.returncode)+'\n')
        return classify(path.read_text(),c.returncode,case,a.prefetch,a.slots)
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results=list(pool.map(run,cases))
    (a.outdir/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    for r in results:
        print(f"{r['profile']} D{r['D']} W{r['W']} load{r['load']}: {r['verdict']} {r['ontime']}/{r['rows']} rows on time; {r['complete']} complete; min slack {r['slack_min']}; {r['blit_done']} blit words; {r['pcm_checks']} PCM checks")
if __name__=='__main__':main()

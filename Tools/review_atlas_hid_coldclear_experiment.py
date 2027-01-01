#!/usr/bin/env python3
"""Read-only local experimental evidence gate, never physical authorization."""
import argparse,hashlib,json,re
from pathlib import Path
from atlas_hid_coldclear_experiment import BASE_PIN,PIN
from atlas_45mhz_profile import need

EXPECTED_SCENE_SHA="8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a"
BAD=re.compile(r'^(?:FATAL:|Traceback \(most recent call last\):|(?:subprocess\.)?TimeoutExpired:|AssertionError:)',re.M)
def unique(text,pat,msg):
    hits=list(re.finditer(pat,text,re.M));need(len(hits)==1,msg);return hits[0]
def clean(text):
    need(not BAD.search(text),'test failed or timed out')

def auth(text,wrong):
    clean(text)
    unique(text,'^EXPERIMENTAL: isolated copied RTL pin only; production pin untouched '+PIN+'$','missing exact experimental board pin')
    want=('old-coldclear '+BASE_PIN) if wrong else ('pinned '+PIN)
    unique(text,'^Running actual exact typed ROM readback '+want+'$','wrong input ROM identity')
    for stage in ('written','verified'):
        unique(text,r'^HID exact loader '+stage+' 90112$','incomplete loader '+stage)
    m=unique(text,r'^PASS document board services lifetime=2 wrong=([01]) typed=(\d+) checks=(\d+) retires=(\d+) HID=1 key_reads=(\d+)$','missing terminal auth result')
    iswrong,typed,checks,retired,key=map(int,m.groups())
    need(iswrong==int(wrong) and typed==180228,'wrong authority or operation count')
    if wrong:need(checks>=5322448 and retired==key==0,'old exact pin insufficiently rejected')
    else:need(checks>=5322485 and retired>0 and key>0,'new exact pin insufficiently admitted')
    return dict(typed=typed,checks=checks,retirements=retired,key_reads=key)

def desktop(text):
    clean(text)
    unique(text,'^EXPERIMENTAL direct fixture only, NOT physical AFSM5 trust pin '+PIN+'$','wrong direct-fixture input')
    unique(text,r'^PASS native VERSION typed through real guest HAL, exact response in text shadow, (\d+) checks$','missing native VERSION')
    reads=re.findall(r'^DESKTOP GUARD page=\s*\d+ PC=[0-9a-f]{4} inst=[0-9a-f]{4} A=[0-9a-f]{4} D=\S+ M=(\S+) read=1$',text,re.M)
    need(len(reads)>=54 and all(re.fullmatch(r'[0-9a-f]{4}',v) for v in reads),'unknown/incomplete scene guard reads')
    unique(text,r'^DESKTOP GUARD page=\s*0 PC=2a87 inst=f550 A=0ef8 D=0000 M=0000 read=1$','old RAM3832 failure not passed')
    unique(text,r'^DESKTOP GUARD page=\s*0 PC=2acd inst=e305 A=2b03 D=0000 M=\S+ read=0$','old branch not passed')
    unique(text,r'^DESKTOP GUARD page=\s*0 PC=2b02 inst=ea87 A=5ca3 D=000f M=\S+ read=0$','scene stage never entered')
    result={'guard_reads':len(reads),'presentation_complete':False,'full_frame_complete':False}
    lines=re.findall(r'^PASS native DESKTOP typed through guest HAL; actual acknowledged mode, DDR writes (\d+), visible pixel samples (\d+) distinct from first (\d+); not full frame compare$',text,re.M)
    if not lines:
        need('PASS exact ROM boot DDR=1' not in text,'terminal boot without desktop result')
        return result
    need(len(lines)==1,'ambiguous desktop result')
    writes,visible,different=map(int,lines[0])
    need(writes>=204960 and visible>1000 and 0<different<visible,'insufficient actual render evidence')
    end=unique(text,r'^PASS exact ROM boot DDR=1 checks=(\d+) retired=(\d+) key_reads=(\d+) bank_reqs=(\d+) bank_writes=(\d+)$','missing final desktop execution')
    counts=list(map(int,end.groups()))
    need(counts[0]>=100 and counts[1]>0 and counts[2]>0 and counts[3]>0 and counts[4]>0,'invalid actual terminal counts')
    result.update(presentation_complete=True,ddr_writes=writes,visible_samples=visible,distinct_from_first=different,terminal_checks=counts[0],retired=counts[1])
    return result

def full_frame(text,frame,result):
    # A sampled acknowledged mode is not full-frame evidence. Require
    # actual pixel raster extent, no missing pixels, and exact file bytes.
    announced=re.findall(r'^NATIVE FRAME raster=1650x750 active=(\d+) different=(\d+) misses=(\d+)$',text,re.M)
    passed=re.findall(r'^PASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only$',text,re.M)
    sha_line=re.findall(r'^PASS actual scanout PPM extent and SHA256 ([0-9a-f]{64})$',text,re.M)
    if not (announced or passed or sha_line or frame):
        return
    need(result['presentation_complete'] and len(announced)==len(passed)==len(sha_line)==1 and frame is not None,
         'incomplete full-frame evidence')
    active,different,misses=map(int,announced[0])
    need(active==1280*720 and 0<different<active and misses==0,'native frame extent/miss result')
    header=b'P6\n1280 720\n255\n'
    need(frame.is_file() and not frame.is_symlink() and frame.stat().st_size==len(header)+active*3,'invalid exact frame artifact')
    raw=frame.read_bytes()
    need(raw.startswith(header) and hashlib.sha256(raw).hexdigest()==sha_line[0],'frame artifact digest mismatch')
    need(sha_line[0]==EXPECTED_SCENE_SHA,'actual raster differs from independent exact ROM scene oracle')
    pixels=raw[len(header):];first=pixels[:3]
    need(sum(pixels[i:i+3]!=first for i in range(0,len(pixels),3))==different,'frame color-count mismatch')
    result.update(full_frame_complete=True,full_frame_pixels=active,full_frame_misses=misses,frame_sha256=sha_line[0],exact_scene_match=True)

def cli(text):
    clean(text)
    for enable in (0,1):
        unique(text,rf'^PASS 19 PC UBSan/ARM CLI cases; target-enable={enable}, no actual device accessed$','missing host exact-pin CLI result')
    return 38

def witness(text):
    clean(text);unique(text,r'^PASS actual ADW1/CDC typed coherent observations and nonreused nonce$','missing actual witness')
    unique(text,r'^PASS 60 typed actual witness client checks, 26 fault classes fail closed, no retry$','missing exact witness result')
    return 60

def review(paths,frame=None):
    data={};hashes={}
    for name,p in paths.items():
        need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=160_000_000,'invalid local test evidence '+name)
        raw=p.read_bytes();data[name]=raw.decode('utf-8');hashes[name]=hashlib.sha256(raw).hexdigest()
    a=auth(data['accept'],False);r=auth(data['reject'],True)
    d=desktop(data['desktop'])
    if d['presentation_complete'] or frame:full_frame(data['desktop'],frame,d)
    return {'experimental_rom_sha256':PIN,'old_marker_only_rom_sha256':BASE_PIN,'accept':a,'reject':r,'desktop':d,
        'paired_cli_cases':cli(data['cli']),'witness_checks':witness(data['witness']),
        'evidence_sha256':hashes,'ready_for_source_pin_review':d['full_frame_complete'],
        'physical_access_allowed':False,'boot_qualified':False,'provider_qualified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('accept','reject','desktop','cli','witness'):p.add_argument(n,type=Path)
    p.add_argument('--frame',type=Path);a=p.parse_args();paths={n:getattr(a,n) for n in ('accept','reject','desktop','cli','witness')}
    print(json.dumps(review(paths,a.frame),indent=2,sort_keys=True))

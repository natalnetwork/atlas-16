#!/usr/bin/env python3
"""Read-only local experimental evidence gate, never physical authorization."""
import argparse,hashlib,json,re
from pathlib import Path
from atlas_hid_coldclear_experiment import BASE_PIN,PIN
from atlas_45mhz_profile import need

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
    result={'guard_reads':len(reads),'presentation_complete':False}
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

def cli(text):
    clean(text)
    for enable in (0,1):
        unique(text,rf'^PASS 19 PC UBSan/ARM CLI cases; target-enable={enable}, no actual device accessed$','missing host exact-pin CLI result')
    return 38

def witness(text):
    clean(text);unique(text,r'^PASS actual ADW1/CDC typed coherent observations and nonreused nonce$','missing actual witness')
    unique(text,r'^PASS 60 typed actual witness client checks, 26 fault classes fail closed, no retry$','missing exact witness result')
    return 60

def review(paths):
    data={};hashes={}
    for name,p in paths.items():
        need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=160_000_000,'invalid local test evidence '+name)
        raw=p.read_bytes();data[name]=raw.decode('utf-8');hashes[name]=hashlib.sha256(raw).hexdigest()
    a=auth(data['accept'],False);r=auth(data['reject'],True)
    d=desktop(data['desktop'])
    return {'experimental_rom_sha256':PIN,'old_marker_only_rom_sha256':BASE_PIN,'accept':a,'reject':r,'desktop':d,
        'paired_cli_cases':cli(data['cli']),'witness_checks':witness(data['witness']),
        'evidence_sha256':hashes,'ready_for_source_pin_review':d['presentation_complete'],
        'physical_access_allowed':False,'boot_qualified':False,'provider_qualified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('accept','reject','desktop','cli','witness'):p.add_argument(n,type=Path)
    print(json.dumps(review(vars(p.parse_args())),indent=2,sort_keys=True))

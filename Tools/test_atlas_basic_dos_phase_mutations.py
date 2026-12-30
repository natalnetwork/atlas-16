"""Reject compiling machine-code mutants on actual native phase workload."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(candidate,media):
    html=(candidate/'candidate.html').read_text();labels=(candidate/'labels.json').read_text();l=json.loads(labels)
    a=re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',html);original=json.loads(a[1]);off=lambda n:l[n][1]+(l[n][0] or 0)*8192
    def one(pattern,lo,hi):
        hits=[i for i in range(lo,hi) if original[i:i+len(pattern)]==pattern];assert len(hits)==1,(pattern,hits);return hits[0]
    busy=original[:];p=one([3277,64528,l['BP_PHASE_TRAP'][1],58117],off('BP_PHASE_ENTER'),off('BP_PHASE_ACQUIRE_STORE'));busy[p+3]=58128
    inverse=original[:];p=one([9927,64528,9930,61584,59344,l['BP_PHASE_TRAP'][1],58117],off('BP_PHASE_RELEASE'),off('BP_PHASE_CLEAR_LOOP'));inverse[p+6]=58128
    sweep=original[:];p=off('BP_PHASE_CLEAR_LOOP');assert sweep[p+5]==3200;sweep[p+5]=3201
    for name,value,expected in [('entry busy guard skip',busy,'entry-bank-busy must trap'),('inverse integrity skip',inverse,'watermark restore must match phase acquire'),('incomplete sweep',sweep,'terminal clears exactly before phase release 3200')]:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);mut=html[:a.start(1)]+json.dumps(value,separators=(',',':'))+html[a.end(1):];old='const ROM='+json.dumps(original[:32768],separators=(',',':'))+';';new='const ROM='+json.dumps(value[:32768],separators=(',',':'))+';';assert mut.count(old)==1;mut=mut.replace(old,new,1);(d/'candidate.html').write_text(mut);(d/'labels.json').write_text(labels)
            q=subprocess.run(['node',str(ROOT/'Software/simulator/test_basic_dos_phase.cjs'),str(d/'candidate.html'),str(d/'labels.json'),str(media),str(d/'ledger.json')],capture_output=True,text=True,timeout=140)
            assert q.returncode!=0 and expected in q.stderr,(name,q.returncode,q.stderr[-1500:]);print('PASS rejected compiling mutant:',name)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('media',type=Path);a=p.parse_args();main(a.candidate.resolve(),a.media.resolve())

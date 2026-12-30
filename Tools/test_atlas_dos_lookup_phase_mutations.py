"""Reject live host-lease and inert native boundary guard mutants."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(candidate,media):
    html=(candidate/'candidate.html').read_text();labels=(candidate/'labels.json').read_text();l=json.loads(labels)
    a=re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',html);original=json.loads(a[1]);off=lambda n:l[n][1]+(l[n][0] or 0)*8192
    trap=l['BP_PHASE_TRAP'][1]
    def native(pattern):
        hits=[i for i in range(off('BP_PHASE_ENTER'),off('BP_PHASE_ACQUIRE_STORE')) if original[i:i+len(pattern)]==pattern];assert len(hits)==1,(pattern,hits)
        changed=original[:];changed[hits[0]+len(pattern)-1]=58128
        return html[:a.start(1)]+json.dumps(changed,separators=(',',':'))+html[a.end(1):]
    def host(old,new):
        assert html.count(old)==1;return html.replace(old,new,1)
    mutants=[('legacy count check',native([3522,64528,47,62672,trap,58117]),'legacy-count-mismatch must trap'),
             ('count bound check',native([256,58576,trap,58113]),'oversize must trap'),
             ('active drop clobber',host('if(!this.#nativeBasicPhase&&this.mem[9926]===0){this.mem[3254]=0;this.mem.fill(0,3250,3254);}','this.mem[3254]=0;this.mem.fill(0,3250,3254);'),'retire must not write active BASIC line index'),
             ('host token rotation skipped',host('this.#nativeBasicPhase=true;this.#nativeDrop();h.rotate();','this.#nativeBasicPhase=true;this.#nativeDrop();'),'isVerifiedMountCurrent(oldMount)')]
    for name,value,expected in mutants:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'candidate.html').write_text(value);(d/'labels.json').write_text(labels)
            q=subprocess.run(['node',str(ROOT/'Software/simulator/test_dos1f4_basic_phase.cjs'),str(d/'candidate.html'),str(d/'labels.json'),str(media),str(d/'ledger.json')],capture_output=True,text=True,timeout=140)
            assert q.returncode!=0 and expected in q.stderr,(name,q.returncode,q.stdout[-1000:],q.stderr[-1500:]);print('PASS rejected compiling mutant:',name,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('media',type=Path);a=p.parse_args();main(a.candidate.resolve(),a.media.resolve())

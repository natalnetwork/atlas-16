"""Three compiling semantic mutants of the actual linked functional image."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(candidate,baseline,capture,lifetime):
    html=(candidate/'candidate.html').read_text();labels=(candidate/'labels.json').read_text();l=json.loads(labels)
    a=re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',html);original=json.loads(a[1]);
    off=lambda n:l[n][1]+(l[n][0] or 0)*8192
    writes=original[:];p=off('DS_LOOP');assert writes[p+6]==writes[p+14]==16384;writes[p+6]=writes[p+14]=0
    geometry=original[:];needle=[3616,64528,3782,62672,l['DC_SKIP'][1],58117];hits=[i for i in range(off('DC_COMMIT'),off('DC_PUBLISH_B')) if geometry[i:i+6]==needle];assert len(hits)==1;geometry[hits[0]+5]=58128
    drain=original[:];p=off('GFX_PRESENT_VBLANK1');assert drain[p+8]==l['GFX_PRESENT_WAIT'][1];drain[p+8]=l['GFX_PRESENT_VBLANK2'][1]
    for name,value,expected,script in [('unprotected capture',writes,'capture bank must be write-protected','capture'),('commit geometry skip',geometry,'geometry no new receipt','lifetime'),('skip second VBlank wait',drain,'actual native VBlank pending before continuation','capture')]:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);mut=html[:a.start(1)]+json.dumps(value,separators=(',',':'))+html[a.end(1):];old='const ROM='+json.dumps(original[:32768],separators=(',',':'))+';';new='const ROM='+json.dumps(value[:32768],separators=(',',':'))+';';assert mut.count(old)==1;mut=mut.replace(old,new,1);(d/'candidate.html').write_text(mut);(d/'labels.json').write_text(labels)
            if script=='capture':args=['test_gfx2c_receipt.cjs',str(d/'candidate.html'),str(d/'labels.json'),str(candidate/'APPS32.IMG'),str(capture),str(d/'ledger.json')]
            else:args=['test_gfx2c_lifetime.cjs',str(d/'candidate.html'),str(d/'labels.json'),str(lifetime),str(baseline/'candidate.html'),str(baseline/'labels.json')]
            q=subprocess.run(['node',str(ROOT/'Software/simulator'/args[0]),*args[1:]],capture_output=True,text=True,timeout=140)
            assert q.returncode!=0 and expected in q.stderr,(name,q.returncode,q.stderr[-1500:]);print('PASS rejected compiling mutant:',name)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('baseline',type=Path);p.add_argument('capture',type=Path);p.add_argument('lifetime',type=Path);a=p.parse_args();main(a.candidate.resolve(),a.baseline.resolve(),a.capture.resolve(),a.lifetime.resolve())

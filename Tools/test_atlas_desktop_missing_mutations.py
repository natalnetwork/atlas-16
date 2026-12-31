"""Runnable same-size linked ROM mutants: the acceptance test must reject them."""
import argparse,json,shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import second_pass,ROOT

def ins(s):return int(second_pass([s],{})[0],2)
def main(candidate,vectors):
    l=json.loads((candidate/'labels.json').read_text());raw=(candidate/'instruction_store.rom16le').read_bytes();w=list(struct.unpack('<90112H',raw));html=(candidate/'candidate.html').read_text();pack=lambda a:json.dumps(a,separators=(',',':'))
    def loc(n):p,a=l[n];return a+(p or 0)*8192
    def find(start,pattern,limit):
        x=loc(start);found=[i for i in range(x,x+limit) if w[i:i+len(pattern)]==pattern];assert len(found)==1,(start,found);return found[0]
    terminal=find('DESKTOP_LAUNCH_EVENT',[l['DESKTOP_ALERT_TERMINAL'][1],ins('D;JEQ'),1,ins('D=D-A'),l['DESKTOP_FILES'][1]],55)
    status=find('DESKTOP_PREFLIGHT_OUTPUT_ERROR',[188,ins('D=M'),9,ins('D=D-A')],35)+2
    button=find('DESKTOP_ALERT_HIT',[28673,ins('D=A'),14079,ins('M=D')],80)
    stage=find('GFX_RUN_CLEAR',[854,ins('D=A'),4099,ins('M=D')],30)
    ret=loc('DESKTOP_ALERT_RETURN_WRITE')-2
    mutants=[('legacy Terminal text fallback',terminal,l['DESKTOP_ALERT_TERMINAL'][1],l['SHELL_MODE_TEXT'][1]),('misclassify missing file',status,9,8),('incorrect button action',button,28673,0),('alter scene literal',stage,854,853),('wrong bank restoration',ret,ins('D=M'),ins('D=0'))]
    # Return mutation needs original caller bank nonzero; actual functional
    # desktop always starts page0, so use malformed value 1 instead of zero.
    mutants[-1]=('wrong bank restoration',ret,ins('D=M'),ins('D=1'))
    for name,i,old,new in mutants:
        assert w[i]==old,(name,w[i],old);words=w.copy();words[i]=new
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);h=html
            for a,b in (('const ROM='+pack(w[:32768])+';','const ROM='+pack(words[:32768])+';'),('bankedDesktop('+pack(w)+',','bankedDesktop('+pack(words)+',')):
                assert h.count(a)==1;h=h.replace(a,b,1)
            (d/'candidate.html').write_text(h);(d/'labels.json').write_text(json.dumps(l));shutil.copyfile(candidate/'APPS32.IMG',d/'APPS32.IMG')
            args=[str(d)]+[str(vectors/n) for n in ('missing-apps.img','bad-volume.img','corrupt-app.img','malformed-app.img')]+[str(d/'out.json'),str(vectors/'oracle.json')]
            r=subprocess.run(['node',str(ROOT/'Software/simulator/test_desktop_missing_app.cjs')]+args,capture_output=True,text=True,timeout=120)
            assert r.returncode!=0,'undetected '+name
            assert 'AssertionError' in r.stderr or 'budget pc=' in r.stderr or 'Error: ' in r.stderr,r.stderr[-500:]
            print('REJECT executable linked mutant',name)
    print('PASS',len(mutants),'runnable linked mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.candidate.resolve(),a.vectors.resolve())

"""Runnable actual ROM mutants must fail the full icon/menu MODE-trace test."""
import argparse,json,shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import second_pass,ROOT

def ins(s):return int(second_pass([s],{})[0],2)
def main(candidate):
    l=json.loads((candidate/'labels.json').read_text());raw=(candidate/'instruction_store.rom16le').read_bytes();w=list(struct.unpack('<90112H',raw));html=(candidate/'candidate.html').read_text();pack=lambda a:json.dumps(a,separators=(',',':'))
    def loc(n):p,a=l[n];return a+(p or 0)*8192
    def find(start,pattern,limit):
        x=loc(start);found=[i for i in range(x,x+limit) if w[i:i+len(pattern)]==pattern];assert len(found)==1,(start,found);return found[0]
    key=l['KEY_POLL'][1];mode=l['SHELL_MODE_TEXT'][1]
    start=find('DIRECT_APP_CURSOR_HIDDEN',[l['DESKTOP_PREFLIGHT_NORMAL_RUN'][1],ins('0;JMP')],8)
    close=find('DIRECT_APP_EXIT_HIDDEN',[l['SHELL_APP_RESTORE_DIRECT'][1],ins('0;JMP')],8)
    esc=find('SHELL_DESKTOP_POINTER_POLL',[25,ins('D=M'),140,ins('D=D-A'),key,ins('D;JEQ')],24)+4
    x=find('DESKTOP_CURSOR_UPDATED',[ins('D=D-1'),key,ins('D;JEQ'),l['OVERLAY_GATE_DESKTOP_LAUNCH_EVENT'][1]],18)+1
    menu=find('DESKTOP_LAUNCH_EVENT',[1,ins('D=D-A'),mode,ins('D;JEQ'),key,ins('0;JMP')],60)+2
    mutants=[('text before app',start,l['DESKTOP_PREFLIGHT_NORMAL_RUN'][1],mode),('text after app',close,l['SHELL_APP_RESTORE_DIRECT'][1],l['SHELL_APP_MODE_REQUEST'][1]),('old Escape exits desktop',esc,key,mode),('old X exits desktop',x,key,mode),('no deliberate text menu',menu,mode,key)]
    for name,i,old,new in mutants:
        assert w[i]==old,(name,w[i],old);words=w.copy();words[i]=new
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);h=html
            for a,b in (('const ROM='+pack(w[:32768])+';','const ROM='+pack(words[:32768])+';'),('bankedDesktop('+pack(w)+',','bankedDesktop('+pack(words)+',')):
                assert h.count(a)==1;h=h.replace(a,b,1)
            (d/'candidate.html').write_text(h);(d/'labels.json').write_text(json.dumps(l));shutil.copyfile(candidate/'APPS32.IMG',d/'APPS32.IMG')
            r=subprocess.run(['node',str(ROOT/'Software/simulator/test_desktop_direct_launch.cjs'),str(d)],capture_output=True,text=True,timeout=120)
            assert r.returncode!=0,'undetected '+name
            assert 'AssertionError' in r.stderr or 'budget ' in r.stderr,r.stderr[-600:]
            print('REJECT executable linked mutant',name)
    print('PASS',len(mutants),'runnable direct-launch mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);a=p.parse_args();main(a.candidate.resolve())

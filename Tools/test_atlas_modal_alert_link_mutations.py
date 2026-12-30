"""Runnable, same-size native instruction mutations of the exact linked image.

Each mutated instruction is valid Hack machine code; its existing host
adapter and entry point are preserved. No production source edits.
"""
import argparse,hashlib,json,shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import second_pass,ROOT

def ins(s):return int(second_pass([s],{})[0],2)
def main(base,candidate,vectors,oracle):
    l=json.loads((candidate/'labels.json').read_text());raw=(candidate/'instruction_store.rom16le').read_bytes();w=list(struct.unpack('<90112H',raw));html=(candidate/'candidate.html').read_text();pack=lambda a:json.dumps(a,separators=(',',':'))
    def loc(n):p,a=l[n];return a+(p or 0)*8192
    def find(start,pattern,limit):
        x=loc(start);found=[i for i in range(x,x+limit) if w[i:i+len(pattern)]==pattern];assert len(found)==1,(start,found);return found[0]
    key=l['KEY_POLL'][1];trap=l['AES_MODAL_TRAP'][1];draw=l['ATX3_GUI_DRAW'][1];p=l['GFX_NATIVE_PRESENT'][1]
    guard=find('AES_EXT_KEY',[13747,ins('D=D|M'),key,ins('D;JNE')],100)+3
    arm=loc('AES_MODAL_KEY_DOWN')+3
    index=loc('AES_MODAL_DRAWN')+3
    present=loc('AES_MODAL_PRESENT')+4
    restore=find('AES_MODAL_RESOLVED',[draw,ins('0;JMP')],50)
    ret=loc('AES_MODAL_RETURN_WRITE')-2
    mutants=[('live-owner admission',guard,ins('D;JNE'),ins('D;JLT'),'owner'),('held-key rearm',arm,ins('D;JEQ'),ins('D;JNE'),'shell'),('app-index restoration',index,ins('M=D'),ins('M=0'),'shell'),('omitted PRESENT',present,p,l['AES_MODAL_PRESENTED'][1],'shell'),('omitted old-scene draw',restore,draw,l['AES_MODAL_RESTORE_DRAWN'][1],'shell'),('incorrect instruction-page restore',ret,ins('D=M'),ins('D=0'),'rtl')]
    for name,i,old,new,kind in mutants:
        assert w[i]==old,(name,w[i],old);words=w.copy();words[i]=new
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            if kind=='rtl':
                (d/'labels.json').write_text(json.dumps(l));(d/'instruction_store.rom16le').write_bytes(struct.pack('<90112H',*words));cmd=['python',str(ROOT/'Tools/test_atlas_modal_alert_link_rtl.py'),str(d)]
            else:
                h=html
                for before,after in (('const ROM='+pack(w[:32768])+';','const ROM='+pack(words[:32768])+';'),('bankedDesktop('+pack(w)+',','bankedDesktop('+pack(words)+',')):
                    assert h.count(before)==1;h=h.replace(before,after,1)
                (d/'candidate.html').write_text(h);(d/'labels.json').write_text(json.dumps(l));shutil.copyfile(candidate/'APPS32.IMG',d/'APPS32.IMG')
                if kind=='owner':cmd=['node',str(ROOT/'Software/simulator/test_modal_alert_owner.cjs'),str(base/'candidate.html'),str(d/'candidate.html'),str(vectors)]
                else:cmd=['node',str(ROOT/'Software/simulator/test_modal_alert_shell.cjs'),str(d),str(base),str(oracle)]
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            assert r.returncode!=0,'undetected '+name
            diagnostic=(r.stdout+'\n'+r.stderr)
            assert ('AssertionError' in diagnostic or 'budget pc=' in diagnostic or ('FATAL:' in diagnostic and kind=='rtl')),diagnostic[-1500:]
            print('REJECT executable linked mutant',name)
    print(f'PASS {len(mutants)} runnable linked-image mutations rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);p.add_argument('oracle',type=Path);a=p.parse_args();main(a.base.resolve(),a.candidate.resolve(),a.vectors.resolve(),a.oracle.resolve())

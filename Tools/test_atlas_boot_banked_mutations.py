"""Runnable machine-code mutations against actual cold-boot paths."""
import argparse,json,shutil,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import second_pass,ROOT

def ins(s):return int(second_pass([s],{})[0],2)
def main(candidate,vectors):
    l=json.loads((candidate/'labels.json').read_text());raw=(candidate/'instruction_store.rom16le').read_bytes();w=list(struct.unpack('<90112H',raw));html=(candidate/'candidate.html').read_text();pack=lambda a:json.dumps(a,separators=(',',':'))
    def loc(n):p,a=l[n];return a+(p or 0)*8192
    prefix=loc('BOOT_BANK_PARSE_BODY');found=[i+2 for i in range(prefix,prefix+140) if w[i:i+2]==[4096,ins('D=M')]];assert len(found)==1
    p=found[0];value=int.from_bytes(b'BO','little');assert w[p]==value
    d=loc('BOOT_CONF_DESKTOP_OK');assert w[d:d+4]==[1,ins('D=A'),14109,ins('M=D')]
    inv=loc('BOOT_BANK_INVALID');assert w[inv:inv+2]==[14109,ins('M=0')]
    mutants=[('damaged key prefix',p,value,value^1),('ignore configured desktop',d,1,0),('unsafe invalid preference',inv+1,ins('M=0'),ins('M=1'))]
    for name,i,old,new in mutants:
        assert w[i]==old;words=w.copy();words[i]=new
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);h=html
            for a,b in (('const ROM='+pack(w[:32768])+';','const ROM='+pack(words[:32768])+';'),('bankedDesktop('+pack(w)+',','bankedDesktop('+pack(words)+',')):
                assert h.count(a)==1;h=h.replace(a,b,1)
            (folder/'candidate.html').write_text(h);(folder/'labels.json').write_text(json.dumps(l));shutil.copyfile(candidate/'APPS32.IMG',folder/'APPS32.IMG')
            r=subprocess.run(['node',str(ROOT/'Software/simulator/test_atlas_native_boot_mode.cjs'),str(folder),str(vectors)],capture_output=True,text=True,timeout=120)
            assert r.returncode!=0,'undetected '+name
            assert 'AssertionError' in r.stderr or 'boot budget' in r.stderr,r.stderr[-600:]
            print('REJECT executable linked mutant',name)
    # Actual synchronous hardware harness exercises all 0..3 saved
    # selectors. Forcing restore0 must be rejected on a nonzero selector.
    p=loc('BOOT_BANK_RETURN_WRITE');assert w[p]==ins('M=D')
    words=w.copy();words[p]=ins('M=0')
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        (folder/'instruction_store.rom16le').write_bytes(struct.pack('<90112H',*words))
        (folder/'labels.json').write_text(json.dumps(l))
        r=subprocess.run(['python',str(ROOT/'Tools/test_atlas_boot_banked_rtl.py'),str(folder)],capture_output=True,text=True,timeout=240)
        assert r.returncode!=0 and 'exact checked selector order' in r.stdout,'undetected wrong selector restoration'
        print('REJECT executable linked mutant wrong saved selector')
    print('PASS',len(mutants)+1,'runnable boot-bank mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.candidate.resolve(),a.vectors.resolve())

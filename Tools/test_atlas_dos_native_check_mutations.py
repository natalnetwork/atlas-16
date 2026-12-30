"""Semantic mutants must fail the actual shell/native-check harness."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,vectors):
    html=candidate.read_text();labels=(candidate.parent/'labels.json').read_text();l=json.loads(labels)
    a=re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',html)
    words=json.loads(a[1]);at=l['PUBLISH_CRC_DONE'][1]+l['PUBLISH_CRC_DONE'][0]*8192
    assert words[at+5]==words[at+11]==58117
    # Compile a real machine-code mutant (D;JNE -> D=D) at both tested
    # CRC comparisons. No changed control addresses or lifecycle fields.
    for i in (at+5,at+11):words[i]=58128
    native=html[:a.start(1)]+json.dumps(words,separators=(',',':'))+html[a.end(1):]
    old='''if(!s||s.phase!=="checked"||p.mount!==this.currentVerifiedMount()||!this.#nativeState(s,4,s.next)||
     !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)){this.#nativeFail();return null;}'''
    assert html.count(old)==1
    host=html.replace(old,'''if(!s||s.phase!=="checked"||p.mount!==this.currentVerifiedMount()||!this.#nativeState(s,4,s.next)){this.#nativeFail();return null;}''')
    for name,value,expected in [('native CRC skip',native,'CRC failure must block native commit'),('host retained check skip',host,'retained-bank corruption must revoke receipt')]:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'candidate.html').write_text(value);(d/'labels.json').write_text(labels)
            p=subprocess.run(['node',str(ROOT/'Software/simulator/test_dos1f4_native_check.cjs'),str(base),str(d/'candidate.html'),str(vectors),str(d/'ledger.json')],capture_output=True,text=True,timeout=100)
            assert p.returncode!=0 and expected in p.stderr,(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:])
            print('PASS rejected compiling mutant:',name)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.base.resolve(),a.candidate.resolve(),a.vectors.resolve())

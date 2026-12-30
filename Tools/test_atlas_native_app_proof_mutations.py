"""Reject compiling semantic mutants with real native app paths."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,vectors):
    html=candidate.read_text();labels=(candidate.parent/'labels.json').read_text()
    def mutate(old,new):
        assert html.count(old)==1,old
        return html.replace(old,new,1)
    cases=[
      ('decoded file-store data',mutate('||out!==e.words[this.stores])return this.fail();',' )return this.fail();'),'decoded-file-store','decoded-file-store must not produce app proof'),
      ('decoded image-store data',mutate('||out!==e.words[this.copyStores])return this.fail();',' )return this.fail();'),'decoded-copy-store','decoded-copy-store must not produce app proof'),
      ('file checksum branch witness',mutate('||this.finalChecks!==3||','||'),'force-file-final','force-file-final must not produce app proof'),
      ('actual opcode/operand validation witness',mutate('||this.validationReads!==2*n||this.validationDone!==n',''),'force-atx-validation','force-atx-validation must not produce app proof'),
      ('copied code recheck',mutate('imageMatches(c){const m=c.mem,e=this.e;for(let i=0;i<e.imageWords;i++)if(m[this.imageAddress(i)]!==e.words[i])return false;return true;}','imageMatches(c){return true;}'),'copy-tamper','copy-tamper must not produce app proof'),
      ('owner issue witness',mutate('if(this.path!==7||!this.consumed||!this.high||!this.owner||!this.ownerMatches(c)||!this.imageMatches(c))','if(!this.ownerMatches(c)||!this.imageMatches(c))'),'force-owner','force-owner must not produce app proof'),
      ('protected metadata before publication',mutate('&&s.cache.every((v,i)=>m[6912+i]===v)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);','&&s.cache.every((v,i)=>m[6912+i]===v);'),'retained-bank','retained-bank must not produce app proof'),
      ('live proof revalidation',mutate('return this.receipt&&this.live(c,token)&&this.boundaryMatches(c,idle)&&this.imageMatches(c)&&metadata()?this.receipt:null;','return this.receipt;'),'live-bank-revoke','assert(!proof(c))'),
      ('explicit filename/mode scope',mutate('&&\n    (!appArm||(appArm.lookupArm===arm.arm&&appArm.mode===(this.mem[9664]===3?"GUI":this.mem[9664]===1?"TEXT":null)&&AtlasNativeAppProofAPI.packedName(appArm.filename).every((v,i)=>v===this.mem[93+i])))',''),'wrong-name','Expected values to be strictly equal')]
    for name,value,mode,expected in cases:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'candidate.html').write_text(value);(d/'labels.json').write_text(labels)
            q=subprocess.run(['node',str(ROOT/'Software/simulator/test_dos1f4_app_proof.cjs'),str(base),str(d/'candidate.html'),str(vectors),str(d/'ledger.json'),mode],capture_output=True,text=True,timeout=140)
            assert q.returncode!=0 and expected in q.stderr,(name,q.returncode,q.stdout[-1000:],q.stderr[-1500:]);print('PASS rejected compiling mutant:',name,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.base.resolve(),a.candidate.resolve(),a.vectors.resolve())

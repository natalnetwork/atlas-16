"""Reject compiling trusted-host owner publication/read-path mutants."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,vectors):
    html=candidate.read_text();labels=(candidate.parent/'labels.json').read_text()
    def mutate(old,new,body=html):
        assert body.count(old)==1,old
        return body.replace(old,new,1)
    # The CRC-valid tamper is accepted by the native CRC alone, but both
    # actual expected reads and a whole-bank comparison are host proofs.
    start=html.index(' #nativeOwnerRetired(');end=html.index(' #nativeOwnerRecordRead(',start);part=html[start:end]
    wrong=mutate('||y!==s.records[i>>4]?.[i&15]','',part);bad=html[:start]+wrong+html[end:]
    start=bad.index(' #nativeOwnerMetadata(');end=bad.index(' #nativeOwnerFinish(',start);part=bad[start:end]
    bad=bad[:start]+mutate('&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)','',part)+bad[end:]
    cases=[
      ('independent protected bank evidence',bad,'crc-valid-tamper','crc-valid-tamper must not produce owner grant'),
      ('actual native commit witness',mutate('||o.reads!==16*o.s.count||o.stores!==7',''),'forced-return','forced-return must not produce owner grant'),
      ('unauthorized marker request',mutate('&&(this.mem[3254]===6||this.mem[3254]===1))this.#nativeDrop();','&&(this.mem[3254]===6||this.mem[3254]===1)){}'),'fake-marker6','fake-marker6'),
      ('mid-query exact record read',mutate('if(this.#nativeOwnerProof)this.#nativeOwnerRecordRead(w,oldA,y);','/* disabled witness */'),'private-record-tamper','Expected values to be strictly deep-equal'),
      ('live metadata revalidation',mutate('if(!this.#nativeOwnerLive(o)||!this.#nativeOwnerMetadata(o)){this.#nativeDrop();return null;}','if(!this.#nativeOwnerLive(o)){this.#nativeDrop();return null;}'),'live-cache','assert(!grant(c))')]
    # Remove exactly the second (entry metadata) alternative, not the
    # independent proof lifecycle check. Derive the numeric hook PCs.
    import json
    l=json.loads(labels);a=l['DOS1D_CALL_QUERY'][1];b=l['DOS1D_CALL_FILE'][1]
    cases.insert(4,('private entry metadata check',mutate(f'||((pc==={a}||pc==={b})&&!this.#nativeOwnerMetadata(this.#nativeOwnerProof))',''),'private-entry-cache','Expected values to be strictly equal'))
    for name,value,mode,expected in cases:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'candidate.html').write_text(value);(d/'labels.json').write_text(labels)
            q=subprocess.run(['node',str(ROOT/'Software/simulator/test_dos1f4_owner_publish.cjs'),str(base),str(d/'candidate.html'),str(vectors),str(d/'ledger.json'),mode],capture_output=True,text=True,timeout=140)
            assert q.returncode!=0 and expected in q.stderr,(name,q.returncode,q.stdout[-1000:],q.stderr[-1500:]);print('PASS rejected compiling host mutant:',name,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.base.resolve(),a.candidate.resolve(),a.vectors.resolve())

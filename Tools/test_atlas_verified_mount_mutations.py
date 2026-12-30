"""Semantic compiling mutations of explicit verified-mount host evidence."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SIM=ROOT/'Software/simulator'
def run(args,success):
    p=subprocess.run(args,text=True,capture_output=True,timeout=90)
    if success:assert p.returncode==0,p.stderr
    else:assert p.returncode!=0 and 'AssertionError' in p.stderr,p.stderr
    return p
def main(a):
    s=(SIM/'atlas_verified_mount.js').read_text()
    unit=[
        ('opaque_pin','if(this.#arm||!this.#media.isVerified(receipt))','if(this.#arm||!receipt)'),
        ('duplicate_arm','if(this.#arm||!this.#media.isVerified(receipt))','if(!this.#media.isVerified(receipt))'),
        ('shell_request','request=this.#request,authorized=!!request&&!!arm','request=this.#request??{completion:o.completion},authorized=!!arm'),
        ('read_sequence','||lba!==s.nextLBA||lba>s.meta.header[1]','||lba>s.meta.header[1]'),
        ('record_words','!equal(o.words,s.meta.records[i])','false'),
        ('cache_match','equal(o.header,s.meta.header)&&equal(o.cache,s.meta.cache)','equal(o.header,s.meta.header)'),
        ('lookup_result','||!equal(o.result,r?r.slice(10,15):[0,0,0,0,0])',''),
        ('completion','o.completion!==((s.completion+1)&65535)','false'),
        ('sparse_words','for(let i=0;i<a.length;i++)if(!Object.hasOwn(a,i)||a[i]!==b[i])return false;\n return true;','return a.every((v,i)=>v===b[i]);'),
        ('query_name','canonicalName(o.query.slice(1),o.query[0])===null','false'),
    ]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for f in ('atlas_immutable_media.js','test_verified_mount.cjs'):(d/f).write_bytes((SIM/f).read_bytes())
        module=d/'atlas_verified_mount.js'
        # Entry and lookup-result mutations require the actual fixture
        # fault vectors; remaining unit mutations are independently tested.
        for name,old,new in unit:
            assert s.count(old)==1,name
            changed=s.replace(old,new,1);module.write_text(changed)
            run(['node','--check',str(module)],True)
            if name in ('record_words','lookup_result'):
                html=a.candidate.read_text();assert html.count(s)==1
                mutant=d/(name+'.html');mutant.write_text(html.replace(s,changed,1))
                run(['node',str(SIM/'test_dos1f2_mount.cjs'),str(a.baseline),str(mutant),str(a.vectors)],False)
            else:
                run(['node',str(d/'test_verified_mount.cjs')],False)
            print('rejected compiling semantic mutant',name)
        html=a.candidate.read_text()
        for name,old,new in [
            ('omit_native_entry','h.observeEntry({index:i,pointer,words:pointer>=3840&&pointer<=4080?Array.from(this.mem.slice(pointer,pointer+16)):[]});return;','return;'),
            ('omit_lookup_terminal','if(pc===2616&&h.phase==="lookup-result"){h.observeLookupComplete(this.#mountObservation());return;}','if(pc===2616&&h.phase==="lookup-result"){return;}'),
            ('omit_shell_request','if(pc===6163){h.observeMountRequest(this.#mountObservation());return;}','if(pc===6163){return;}')]:
            assert html.count(old)==1,name
            mutant=d/(name+'.html');mutant.write_text(html.replace(old,new,1))
            run(['node',str(SIM/'test_dos1f2_mount.cjs'),str(a.baseline),str(mutant),str(a.vectors)],False)
            print('rejected real runtime hook mutant',name)
    print('PASS 13 semantic mutation controls')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);main(p.parse_args())

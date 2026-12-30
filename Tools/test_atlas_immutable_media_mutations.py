"""Negative controls for media ownership protocol and real mount hook."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SIM=ROOT/"Software/simulator"
def run(args,success):
    p=subprocess.run(args,text=True,capture_output=True,timeout=60)
    if success:
        assert p.returncode==0,p.stderr
    else:
        assert p.returncode!=0 and ("AssertionError" in p.stderr or "Missing expected rejection" in p.stderr),p.stderr
    return p
def main():
    a=argparse.ArgumentParser();a.add_argument("baseline",type=Path);a.add_argument("candidate",type=Path);a.add_argument("disk",type=Path);opt=a.parse_args()
    src=(SIM/"atlas_immutable_media.js").read_text()
    mutants=[
        ("copy_in","bytes===null?null:new Uint8Array(bytes)","bytes===null?null:bytes"),
        ("copy_out","return this.#token?new Uint8Array(this.#bytes):null","return this.#token?this.#bytes:null"),
        ("token_identity","token!==this.#token||!Number","token.generation!==this.#token?.generation||!Number"),
        ("rotate_receipt","this.#ensure();this.#invalidate();if(this.#bytes)this.#token=fresh();","this.#ensure();if(this.#bytes)this.#token=fresh();"),
        ("async_attempt","token!==this.#token||attempt!==this.#attempt","token!==this.#token"),
        ("shared_buffer","arrayBufferLength.call(bufferOf.call(bytes));","void bufferOf.call(bytes);"),
    ]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);test=path/"test_immutable_media.cjs";test.write_bytes((SIM/test.name).read_bytes())
        for name,old,new in mutants:
            assert src.count(old)==1,name
            module=path/"atlas_immutable_media.js";module.write_text(src.replace(old,new,1))
            run(["node","--check",str(module)],True)
            run(["node",str(test)],False)
            print("rejected compiling mutant",name)
        html=opt.candidate.read_text()
        old='if(this.storageBusy||this.storageDone)throw Error("Pending sector at mount boundary");\n   this.#media.rotate();'
        assert html.count(old)==1
        changed=path/"mount-mutant.html";changed.write_text(html.replace(old,old.replace("this.#media.rotate();",""),1))
        run(["node",str(SIM/"test_dos1f_media.cjs"),str(opt.baseline),str(changed),str(opt.disk)],False)
        print("rejected actual runtime mount invalidation mutant")
    print("PASS 7 semantic mutation controls")
if __name__=="__main__":main()

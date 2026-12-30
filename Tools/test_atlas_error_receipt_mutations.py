"""Reject compiling observer mutations at true guest boundaries."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate):
    h=(candidate/'candidate.html').read_text()
    original=(ROOT/'Software/simulator/atlas_error_receipt.js').read_text()
    if h.count(original)!=1:raise ValueError('observer source drift')
    mutants={
        'stale_dispatch':('invalidate(s);\n   const m=c.mem;', 's.active=null;s.pending=null;\n   const m=c.mem;'),
        'duplicate_writer':('||a.writer!==null||a.output)a.badWriter=true;', '||a.output)a.badWriter=true;'),
        'basic_without_proof':('const valid=!a.badDetail&&a.detail.length===4&&equal(a.detail,tuple(c))&&w.detail&&equal(a.detail,w.detail);\n   const v=a.detail;', 'const valid=true;\n   const v=tuple(c);'),
        'media_lifetime':('setDisk(bytes){rotate(states.get(this));return super.setDisk(bytes);}', 'setDisk(bytes){return super.setDisk(bytes);}'),
        'outside_same_status':('if(!s.inStep){invalidate(s);return r;}', 'if(!s.inStep){return r;}'),
        'skip_drain':('if(m[146]||c.textPending||m[13619]||c.modeDelay||c.vgaDelay||c.storageBusy||c.storageDone)return;', 'if(false)return;'),
        'fabricated_quarantine':('s.pending==="quarantine"&&c.mem[155]===15', 'c.mem[155]===15'),
        'terminal_without_entry':('s.pending===name&&p===loop+1', 's.pending===null&&p===loop+1'),
    }
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for name,(a,b) in mutants.items():
            if original.count(a)!=1:raise ValueError('mutant anchor '+name)
            code=original.replace(a,b)
            (d/'mutant.js').write_text(code)
            subprocess.run(['node','--check',str(d/'mutant.js')],check=True)
            (d/'mutant.html').write_text(h.replace(original,code))
            cmd=['node',str(ROOT/'Software/simulator/test_err2_receipts.cjs'),str(base/'candidate.html'),str(d/'mutant.html'),str(base/'labels.json'),str(base/'APPS32.IMG'),str(d/'result.json')]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if run.returncode!=1 or 'AssertionError' not in run.stderr:raise AssertionError((name,run.returncode,run.stdout,run.stderr))
            print('PASS rejected compiling mutant',name,flush=True)
    print('PASS',len(mutants),'targeted semantic mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args();main(a.base.resolve(),a.candidate.resolve())

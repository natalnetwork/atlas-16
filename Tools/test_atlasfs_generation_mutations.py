"""Reject runnable transaction mutants using the actual test entry points."""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    source=(ROOT/'Software/tools/atlasfs_generation.py').read_text()
    def once(body,a,b):
        assert body.count(a)==1,a
        return body.replace(a,b,1)
    # Disable exact readback and independent digest (sum16 alone remains).
    bad=once(source,'if expected is not None and word != expected[lba*SECTOR:(lba+1)*SECTOR]:','if False:')
    bad=once(bad,'if _sha(raw) != receipt.sha256:','if False:')
    cases=[
        ('same-sum data substitution',bad,'test_readback_same_checksum_not_accepted'),
        ('blocked write preflight',once(source,'if lba in self.s.blocked_write:','if False:'),'test_explicit_replacement_and_blocked_lba'),
        ('precommit generation check',once(source,'self._read_image(dfd, r.image_name, r, expected=image)\n            if _sig','pass\n            if _sig'),'test_precommit_generation_tamper_and_retained_recovery'),
        ('uncertain after actual rename',once(source,'self.attempted = True  # even a failed syscall may be uncertain','self.attempted = False'),'test_uncertain_replace_and_reconciliation'),
        ('file fsync before readback',once(source,'self.io.sync(fd)\n                witnessed = os.fstat(fd)\n            finally:\n                os.close(fd)\n            self._event("image-synced")','pass\n                witnessed = os.fstat(fd)\n            finally:\n                os.close(fd)\n            self._event("image-synced")'),'test_syscall_order_actual_sync_and_readback'),
        ('parent fsync after replace',once(source,'self.io.sync(dfd)\n            self._event("pointer-dir-synced")','pass\n            self._event("pointer-dir-synced")'),'test_syscall_order_actual_sync_and_readback'),
        ('stale receipt rejection',once(source,'if type(expected) is not Receipt or expected != old.receipt:','if False:'),'test_commit_and_reopen'),
    ]
    for name,value,case in cases:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Tools').mkdir();(root/'Software/tools').mkdir(parents=True)
            shutil.copyfile(ROOT/'Tools/test_atlasfs_generation.py',root/'Tools/test_atlasfs_generation.py')
            shutil.copyfile(ROOT/'Software/tools/atlasfs.py',root/'Software/tools/atlasfs.py')
            (root/'Software/tools/atlasfs_generation.py').write_text(value)
            compile(value,'atlasfs_generation.py','exec')
            p=subprocess.run([sys.executable,str(root/'Tools/test_atlasfs_generation.py'),'TestGeneration.'+case],capture_output=True,text=True,timeout=60)
            assert p.returncode!=0 and 'FAIL:' in p.stderr and case in p.stderr and 'AssertionError' in p.stderr,(name,p.returncode,p.stderr[-1800:])
            print('PASS rejected runnable transaction mutant:',name,flush=True)
if __name__=='__main__':main()

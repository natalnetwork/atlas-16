#!/usr/bin/env python3
"""Check manifest pins and refusal of unsafe fragment destinations, without hardware."""
import tempfile
from pathlib import Path
from package_atlas_hps_media_probe import pinned, build, sha

def refused(fn, message):
    try:
        fn()
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError('unsafe package input accepted')

def main():
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        root=base/'root';root.mkdir()
        (root/'checker').write_bytes(b'approved fixture')
        files={'checker':('libexec/atlas/fsck.fat',sha(b'approved fixture'),0o555)}
        assert pinned(root,files)=={'libexec/atlas/fsck.fat':(b'approved fixture',0o555)}
        (root/'checker').write_bytes(b'changed fixture')
        refused(lambda:pinned(root,files),'pin mismatch')
        (root/'checker').unlink()
        (base/'outside').write_bytes(b'approved fixture')
        (root/'checker').symlink_to(base/'outside')
        refused(lambda:pinned(root,files),'unsafe runtime dependency')
        (root/'checker').unlink()
        refused(lambda:pinned(root,files),'unsafe runtime dependency')
        out=base/'existing';out.mkdir()
        refused(lambda:build(root,root,out),'refusing existing fragment')
        out=base/'dangling';out.symlink_to(base/'no-file')
        refused(lambda:build(root,root,out),'refusing existing fragment')
    print('PASS 6 package pin and destination checks')
if __name__=='__main__':main()

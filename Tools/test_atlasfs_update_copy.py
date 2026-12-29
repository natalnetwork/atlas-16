"""Atomic copy-on-write AtlasFS regular image publication and fault tests."""
from pathlib import Path
import tempfile,sys,subprocess,unittest,os
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import build_image,parse_image,FormatError,update_copy,publish_new_image
class Copy(unittest.TestCase):
    def setUp(self):
        self.files={"A.TXT":b"hello","EMPTY.BAS":b"","DATA.ATX":b"binary\0\xff"}
        self.image=build_image(self.files)
    def test_exact_fresh_and_replace(self):
        self.assertEqual(update_copy(self.image,{"NEW.BAS":b"PRINT 42\n"}),build_image({**self.files,"NEW.BAS":b"PRINT 42\n"}))
        self.assertEqual(update_copy(self.image,{"A.TXT":b"new"},replace=True),build_image({**self.files,"A.TXT":b"new"}))
        self.assertEqual(parse_image(self.image).entries[0].data,b"hello")
        with self.assertRaises(FormatError):update_copy(self.image,{"A.TXT":b"new"})
        with self.assertRaises(FormatError):update_copy(self.image,{"A.TXT":b"new"},replace=1)
        with self.assertRaises(FormatError):update_copy(self.image,{})
        corrupt=bytearray(self.image);corrupt[0]^=1
        with self.assertRaises(FormatError):update_copy(corrupt,{"NEW.BAS":b"x"})
    def test_publication_faults(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"out.img"
            with patch("atlasfs.os.fsync",side_effect=OSError("injected sync")):
                with self.assertRaises(OSError):publish_new_image(out,self.image)
            self.assertFalse(out.exists());self.assertEqual(list(Path(td).iterdir()),[])
            with patch("atlasfs.os.link",side_effect=OSError("injected link")):
                with self.assertRaises(OSError):publish_new_image(out,self.image)
            self.assertFalse(out.exists());self.assertEqual(list(Path(td).iterdir()),[])
            publish_new_image(out,self.image);self.assertEqual(out.read_bytes(),self.image)
            with self.assertRaises(OSError):publish_new_image(out,build_image({"A.TXT":b"x"}))
            self.assertEqual(out.read_bytes(),self.image)
            self.assertEqual(list(Path(td).iterdir()),[out])
            if os.name=="posix":
                next_out=Path(td)/"next.img";sync=os.fsync
                def fault_on_dir(fd):
                    import stat
                    if stat.S_ISDIR(os.fstat(fd).st_mode):raise OSError("injected directory sync")
                    return sync(fd)
                with patch("atlasfs.os.fsync",side_effect=fault_on_dir):
                    with self.assertRaisesRegex(OSError,"published|durability"):publish_new_image(next_out,self.image)
                self.assertEqual(next_out.read_bytes(),self.image)
                self.assertEqual(set(Path(td).iterdir()),{out,next_out})
    def test_cli_no_overwrite_unsafe_inputs(self):
        script=ROOT/"Software/tools/atlasfs.py"
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);image=p/"original.img";image.write_bytes(self.image);source=p/"test.bas";source.write_bytes(b"PRINT 42\n")
            def run(*a):return subprocess.run([sys.executable,str(script),*map(str,a)],capture_output=True,text=True)
            out=p/"updated.img"
            self.assertEqual(run("copy",image,out,f"NEW.BAS={source}").returncode,0)
            self.assertEqual(out.read_bytes(),build_image({**self.files,"NEW.BAS":b"PRINT 42\n"}))
            target=p/"replacement.img"
            self.assertNotEqual(run("copy",image,target,f"A.TXT={source}").returncode,0);self.assertFalse(target.exists())
            self.assertEqual(run("copy",image,target,f"A.TXT={source}","--replace").returncode,0)
            self.assertEqual(target.read_bytes(),build_image({**self.files,"A.TXT":b"PRINT 42\n"}))
            self.assertNotEqual(run("copy",image,image,f"A.TXT={source}","--replace").returncode,0)
            self.assertEqual(image.read_bytes(),self.image)
            self.assertNotEqual(run("copy",image,out,f"NEW.BAS={source}","--replace").returncode,0)
            self.assertNotEqual(run("copy",image,p/"bad.img",f"A={source}",f"A={source}").returncode,0)
            if os.name=="posix":
                link=p/"link.img";link.symlink_to(image)
                self.assertNotEqual(run("copy",image,link,f"NEW.BAS={source}").returncode,0)
                self.assertNotEqual(run("copy",image,p/"dev.img","A=/dev/zero").returncode,0)
                self.assertFalse((p/"dev.img").exists())
            self.assertEqual(image.read_bytes(),self.image)
if __name__=="__main__":unittest.main()

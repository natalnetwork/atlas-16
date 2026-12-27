#!/usr/bin/env python3
"""Windows/Linux exchange folder snapshot round-trip and fail-closed cases."""
import sys,tempfile,unittest,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/tools'))
from atlas_exchange import snapshot_folder,export_image,ExchangeError,canonical
from atlasfs import parse_image, build_image

class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.src=self.root/'exchange';self.src.mkdir()
    def tearDown(self):self.temp.cleanup()
    def test_exact_roundtrip(self):
        entries={'notes.txt':b'line1\r\nline2\n','game.atx':bytes(range(256))*3,'EMPTY':b''}
        for n,b in entries.items():(self.src/n).write_bytes(b)
        image=self.root/'disk.atlasfs'
        report=snapshot_folder(self.src,image)
        self.assertEqual(report['mapping'],{n:n.upper() for n in sorted(entries)})
        volume=parse_image(image.read_bytes())
        self.assertEqual({e.name:e.data for e in volume.entries},{n.upper():b for n,b in entries.items()})
        self.assertEqual({x.name:x.read_bytes() for x in self.src.iterdir()},entries)
        dst=self.root/'export';export_image(image,dst)
        self.assertEqual({p.name:p.read_bytes() for p in dst.iterdir()},{n.upper():b for n,b in entries.items()})
    def test_collision(self):
        (self.src/'a.txt').write_bytes(b'A');(self.src/'A.TXT').write_bytes(b'B')
        if len(list(self.src.iterdir()))!=2:self.skipTest('case-insensitive filesystem')
        with self.assertRaises(ExchangeError):snapshot_folder(self.src,self.root/'disk')
        self.assertFalse((self.root/'disk').exists())
    def test_names(self):
        for name in ('CON.TXT','LPT1','trailing.','x'*17,'música.txt','a b.txt'):
            with self.assertRaises(ExchangeError):canonical(name)
            out=self.root/'disk'
            path=self.src/name
            # Windows itself rejects device names; do not even attempt
            # opening a reserved device spelling on that platform.
            if os.name=='nt':continue
            path.write_bytes(b'x')
            with self.assertRaises(ExchangeError):snapshot_folder(self.src,out)
            self.assertFalse(out.exists());path.unlink()
    def test_no_directories(self):
        (self.src/'sub').mkdir()
        with self.assertRaises(ExchangeError):snapshot_folder(self.src,self.root/'disk')
    def test_symlink(self):
        target=self.root/'secret';target.write_bytes(b'private')
        try:(self.src/'LINK.TXT').symlink_to(target)
        except (OSError,NotImplementedError):self.skipTest('symlink not available')
        with self.assertRaises(ExchangeError):snapshot_folder(self.src,self.root/'disk')
        self.assertFalse((self.root/'disk').exists())
    def test_overwrite(self):
        (self.src/'A').write_bytes(b'A')
        img=self.root/'disk';img.write_bytes(b'KEEP')
        with self.assertRaises((ExchangeError,OSError)):snapshot_folder(self.src,img)
        self.assertEqual(img.read_bytes(),b'KEEP')
        img2=self.root/'disk2';snapshot_folder(self.src,img2)
        dst=self.root/'out';dst.mkdir();(dst/'A').write_bytes(b'KEEP')
        with self.assertRaises((ExchangeError,OSError)):export_image(img2,dst)
        self.assertEqual((dst/'A').read_bytes(),b'KEEP')
    def test_output_inside_folder(self):
        (self.src/'A').write_bytes(b'A')
        with self.assertRaises(ExchangeError):snapshot_folder(self.src,self.src/'DISK')
        self.assertFalse((self.src/'DISK').exists())
    def test_invalid_export(self):
        image=self.root/'disk';image.write_bytes(build_image({'CON.TXT':b'x'}))
        with self.assertRaises(ExchangeError):export_image(image,self.root/'out')
        self.assertFalse((self.root/'out').exists())
    def test_corruption(self):
        image=self.root/'disk';data=bytearray(build_image({'A':b'x'}));data[-512]^=1;image.write_bytes(data)
        with self.assertRaises(ExchangeError):export_image(image,self.root/'out')
        self.assertFalse((self.root/'out').exists())
    def test_limit(self):
        (self.src/'LARGE').write_bytes(b'\0'*(32767*512+1))
        with self.assertRaises(ExchangeError):snapshot_folder(self.src,self.root/'disk')
        self.assertFalse((self.root/'disk').exists())
if __name__=='__main__':unittest.main()

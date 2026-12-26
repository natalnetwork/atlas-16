#!/usr/bin/env python3
"""AtlasFS reference codec checks with canonical and corrupt images."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import build_image, parse_image, sum16, FormatError

def word(data, i, value):
    struct.pack_into("<H",data,2*i,value)

def resign_header(data):
    word(data,10,0)
    word(data,10,(-sum16(data[:512]))&0xffff)

def resign_dir(data):
    ds=struct.unpack_from("<H",data,12)[0]
    word(data,9,sum16(data[512:512*(1+ds)]))
    resign_header(data)

class AtlasFS(unittest.TestCase):
    def setUp(self):
        self.files={"B.BIN":bytes(range(256))*2+b"X","A.TXT":b"Atlas16!","EMPTY":b""}
        self.img=build_image(self.files)
    def test_roundtrip(self):
        volume=parse_image(self.img)
        self.assertEqual([e.name for e in volume.entries],["A.TXT","B.BIN","EMPTY"])
        self.assertEqual({e.name:e.data for e in volume.entries},self.files)
        self.assertEqual(self.img,build_image(dict(reversed(list(self.files.items())))))
        self.assertEqual(len(self.img),5*512)
        self.assertEqual(self.img[:4],b"ATFS")
        self.assertEqual(sum16(self.img[:512]),0)
        self.assertEqual([e.first_lba for e in volume.entries],[2,3,0])
        self.assertEqual([e.sectors for e in volume.entries],[1,2,0])
    def test_golden_wire_format(self):
        # Independent literal header/entry from the spec, not packer output.
        golden=bytearray(1536)
        struct.pack_into("<11H",golden,0,0x5441,0x5346,1,1,3,1,1,1,2,0x024d,0)
        literal_header_sum=sum(golden[i]+256*golden[i+1] for i in range(0,512,2))
        struct.pack_into("<H",golden,20,(-literal_header_sum)&0xffff)
        struct.pack_into("<HH",golden,512,1,1);golden[516]=0x41
        struct.pack_into("<6H",golden,532,2,1,3,0,0x0204,0)
        golden[1024:1027]=b"\x01\x02\x03"
        self.assertEqual(bytes(golden),build_image({"A":b"\x01\x02\x03"}))
        self.assertEqual(parse_image(golden).entries[0].data,b"\x01\x02\x03")
    def test_maximum_volume(self):
        data=bytes(32765*512)
        image=build_image({"MAX":data})
        self.assertEqual(len(image),32767*512)
        self.assertEqual(parse_image(image).entries[0].size_bytes,len(data))
    def test_production_c_media(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);image=td/"atlas.img";image.write_bytes(self.img);exe=td/"media"
            subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                str(ROOT/"Tools/test_atlasfs_media.c"),str(ROOT/"Software/tools/atlas_disk_image.c"),"-o",str(exe)],check=True)
            result=subprocess.run([str(exe),str(image)],capture_output=True,check=True)
            self.assertEqual(result.stdout,self.img)
            self.assertEqual(image.read_bytes(),self.img)
    def test_empty_and_full_directory(self):
        self.assertEqual(len(build_image({})),1024)
        self.assertEqual(len(parse_image(build_image({})).entries),0)
        files={f"F{i:03}":b"" for i in range(256)}
        vol=parse_image(build_image(files))
        self.assertEqual(len(vol.entries),256)
        self.assertEqual(vol.total_sectors,17)
        with self.assertRaises(FormatError):build_image({**files,"OTHER":b""})
    def test_name_and_bounds(self):
        for name in ("", "a","../X","A/B","A B","A\\B",".","A"+16*"B","Å"):
            with self.subTest(name=name),self.assertRaises(FormatError):build_image({name:b"x"})
        with self.assertRaises(FormatError):build_image({"BIG":bytes(32766*512)})
    def reject(self, mutate, repair=None):
        data=bytearray(self.img);mutate(data)
        if repair:repair(data)
        with self.assertRaises(FormatError):parse_image(data)
    def test_bad_header(self):
        for i,v in ((0,0),(2,2),(3,3),(4,32768),(5,2),(6,2),(7,257),(8,9),(11,1)):
            with self.subTest(i=i):self.reject(lambda d:word(d,i,v),resign_header)
        self.reject(lambda d:word(d,10,1))
        for d in (self.img[:-1],self.img+b"\0"*512,self.img[:512],b""):
            with self.assertRaises(FormatError):parse_image(d)
    def test_bad_directory(self):
        # Entry zero starts at word 256; entry one at word 272.
        for i,v in ((256,2),(257,0),(257,17),(258,0x2f2e),(266,3),(267,0),(268,65535),(269,65535),(271,1),(282,2),(283,3),(288+10,1),(304,1)):
            with self.subTest(i=i):self.reject(lambda d:word(d,i,v),resign_dir)
        # Duplicate/unsorted names with correct directory checksum.
        self.reject(lambda d:d.__setitem__(slice(512+32+2,512+32+20),d[512+2:512+20]),resign_dir)
        self.reject(lambda d:word(d,258,0xFFFF))
    def test_bad_content_or_padding(self):
        self.reject(lambda d:d.__setitem__(1024,0xff))
        # Nonzero padding even when the file checksum is recalculated.
        def badpad(d):
            d[1024+100]=1
            word(d,270,sum16(d[1024:1536]))
        self.reject(badpad,resign_dir)
    def test_cli_no_overwrite_duplicate_or_device(self):
        script=ROOT/"Software/tools/atlasfs.py"
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);src=td/"in";src.write_bytes(b"hello");out=td/"disk.img"
            def run(*args):return subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True)
            self.assertEqual(run("pack",out,f"HELLO={src}").returncode,0)
            report=run("inspect",out);self.assertEqual(report.returncode,0)
            self.assertEqual(json.loads(report.stdout)["entries"][0]["name"],"HELLO")
            before=out.read_bytes()
            self.assertNotEqual(run("pack",out,f"NEW={src}").returncode,0);self.assertEqual(out.read_bytes(),before)
            self.assertNotEqual(run("pack",td/"dup.img",f"A={src}",f"A={src}").returncode,0)
            self.assertFalse((td/"dup.img").exists())
            self.assertNotEqual(run("pack",td/"bad.img","A=/dev/zero").returncode,0)
            self.assertFalse((td/"bad.img").exists())
            self.assertNotEqual(run("inspect","/dev/zero").returncode,0)
            if os.name=="posix":
                link=td/"sym";link.symlink_to(src)
                self.assertNotEqual(run("pack",td/"link.img",f"A={link}").returncode,0)
                fifo=td/"pipe";os.mkfifo(fifo)
                self.assertNotEqual(run("pack",td/"fifo.img",f"A={fifo}").returncode,0)
                self.assertFalse((td/"fifo.img").exists())

if __name__=="__main__":unittest.main()

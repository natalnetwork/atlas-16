#!/usr/bin/env python3
"""Classic .hack image input and fixed one-page payload contract."""
import hashlib,struct,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
try:
    from atlas_classic_rom import pack,verify,stage
except ImportError:
    pack=verify=stage=None
class ClassicTest(unittest.TestCase):
    def test_pack(self):
        self.assertIsNotNone(pack)
        raw=b'0000000000000001\r\n1110110000010000\r\n'
        payload,record=pack(raw)
        self.assertEqual(len(payload),65536);self.assertEqual(payload[:4],b'\x01\x00\x10\xec')
        self.assertEqual(payload[4:],bytes(65532));self.assertEqual(record['program_words'],2);self.assertEqual(record['mode'],'classic')
        self.assertEqual(record['pages'],1);self.assertEqual(record['sha256'],hashlib.sha256(payload).hexdigest())
        self.assertTrue(verify(payload,record['sha256']))
        self.assertFalse(verify(payload,'0'*64))
        self.assertFalse(verify(payload[:-1],hashlib.sha256(payload[:-1]).hexdigest()))
        self.assertFalse(verify(b'\x00\x80'+payload[2:],hashlib.sha256(b'\x00\x80'+payload[2:]).hexdigest()))
        self.assertFalse(verify(payload,True))
    def test_limits(self):
        self.assertIsNotNone(pack)
        p,r=pack(b'0111111111111111\n'*32768)
        self.assertEqual(r['program_words'],32768);self.assertEqual(p[-2:],b'\xff\x7f')
        for raw in [b'',b'\n',b'1\n',b'0000000000000002\n',b'1000000000000000\n',b'1101111111111111\n',
                    b'0111111111111111\n'*32769,b'\xef\xbb\xbf0000000000000000\n',b'0000000000000000\r1110000000000000\n',
                    b'0000000000000000\n\n',b'0000000000000000 // comment\n',b' 0000000000000000\n']:
            with self.assertRaises(ValueError):pack(raw)
    def test_all_instruction_prefixes(self):
        self.assertIsNotNone(pack)
        valid=[i for i in range(65536) if i<0x8000 or i>=0xe000]
        self.assertEqual(len(valid),40960)
        # exhaustive classification of MSB prefix with every low 13-bit value;
        # split valid values to satisfy the fixed physical ROM bound.
        for k in range(0,len(valid),32768):
            words=valid[k:k+32768];p,r=pack(''.join(f'{i:016b}\n' for i in words).encode())
            self.assertEqual(p[:2*len(words)],struct.pack('<'+'H'*len(words),*words))
        for word in range(0x8000,0xe000):
            with self.assertRaises(ValueError):pack(f'{word:016b}\n'.encode())
    def test_stage(self):
        self.assertIsNotNone(stage)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'program.hack';p.write_bytes(b'0000000000000000\n')
            out=Path(d)/'classic'
            r=stage(p,out);self.assertEqual((out/'classic.bin').stat().st_size,65536)
            self.assertEqual(r['sha256'],hashlib.sha256((out/'classic.bin').read_bytes()).hexdigest())
            self.assertTrue((out/'classic.json').is_file())
            with self.assertRaises(ValueError):stage(p,out)
            link=Path(d)/'redirect.hack';link.symlink_to(p)
            with self.assertRaises(ValueError):stage(link,Path(d)/'other')
if __name__=='__main__':unittest.main()

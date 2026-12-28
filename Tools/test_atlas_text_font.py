"""Import actual permissively licensed fixed-cell BDF; reject proportional fonts."""
from pathlib import Path
import unittest
from atlas_text_font import import_bdf,pack_font,FontError
ROOT=Path(__file__).resolve().parents[1]
FONT=ROOT/'Software/fonts/terminus-4.48-u14n.bdf'
class FontTest(unittest.TestCase):
 def test_exact_source(self):
  glyphs=import_bdf(FONT.read_text());self.assertEqual(len(glyphs),1354)
  self.assertEqual(glyphs[65],bytes.fromhex('00003c424242427e424242420000'))
  self.assertEqual(glyphs[196][:4],bytes.fromhex('2424003c'))
  self.assertEqual(glyphs[103][-2:],bytes.fromhex('023c'))
  packed=pack_font(glyphs);self.assertEqual(len(packed),4096)
  for code in list(range(32,127))+list(range(160,256)):
   self.assertEqual(packed[code*16:code*16+14],glyphs[code]);self.assertEqual(packed[code*16+14:code*16+16],b'\0\0')
  self.assertEqual(packed[:16],bytes(16));self.assertEqual(packed[127*16:127*16+14],glyphs[63]);self.assertEqual(packed[160*16:160*16+16],bytes(16))
 def test_reject_bad(self):
  src=FONT.read_text()
  mutants=[src.replace('DWIDTH 8 0','DWIDTH 7 0',1),src.replace('BBX 8 14 0 -2','BBX 7 14 0 -2',1),src.replace('SPACING "C"','SPACING "P"',1),src.replace('ENCODING 65\n','ENCODING 66\n',1),src.replace('ENCODING 65\n','ENCODING -1\n',1),src.replace('BITMAP\n00','BITMAP\nZZ',1),src.replace('BITMAP\n00','BITMAP\n0000',1),src.replace('BITMAP\n00','BITMAP',1),src.replace('FONTBOUNDINGBOX 8 14 0 -2','FONTBOUNDINGBOX 8 15 0 -2',1),src.replace('\nENDFONT','\nENDFONT\nEXTRA')]
  for mutant in mutants:
   with self.subTest(mutant=mutants.index(mutant)):
    with self.assertRaises(FontError):import_bdf(mutant)
 def test_missing_latin(self):
  glyphs=import_bdf(FONT.read_text());del glyphs[196]
  with self.assertRaises(FontError):pack_font(glyphs)
if __name__=='__main__':unittest.main()

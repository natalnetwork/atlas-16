"""Experimental, unreachable Writer helper bank extension. No production pin."""
from pathlib import Path
import re
from hackasm import strip_line
ROOT=Path(__file__).resolve().parents[1]
BASE_SHA="d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e"
OLD,NEW,LAST=12000,5500,12410
FILES=(
 ("graphics_dirty_word",((12000,12012),)),
 ("graphics_dirty_packet_decode",((12020,12036),)),
 ("graphics_dirty_packet_replay",((12000,12012),(12020,12036))),
 ("graphics_writer_receipt_store",((12040,12125),)),
 ("graphics_writer_font_capture",((12139,12192),)),
 ("graphics_writer_damage_row",((12200,12280),)),
 ("graphics_writer_glyph_row",((12290,12308),)),
 ("graphics_writer_damage_address",((12310,12325),)),
 ("graphics_writer_damage_row_pack",((12200,12280),(12310,12325),(12330,12410))),
)
def relocate(src,ranges,old_last=LAST):
 result=[];touched=set()
 for line in src.splitlines():
  token=strip_line(line)
  if (m:=re.fullmatch(r'@(\d+)',token)) and OLD<=int(m[1])<=old_last:
   a=int(m[1])
   if not any(lo<=a<=hi for lo,hi in ranges):raise ValueError(f'unknown helper scratch {a}')
   touched.add(a);line=token.replace(str(a),str(a-OLD+NEW))
  result.append(line)
 if not touched:raise ValueError('empty relocation')
 return '\n'.join(result)+'\n',touched
def append_unreachable(wide):
 tokens=[strip_line(s) for s in wide.splitlines() if strip_line(s)]
 if tokens[-1].replace(' ','')!='0;JMP':raise ValueError('page4 fallthrough')
 out=[wide,'\n(WR_DAMAGE_CODE_START)\n']
 for name,ranges in FILES:
  mapped,_=relocate((ROOT/'Software/os'/f'{name}.asm').read_text(),ranges);out.append(mapped)
 out.append('(WR_DAMAGE_CODE_END)\n@FAIL\n0;JMP\n')
 return ''.join(out)

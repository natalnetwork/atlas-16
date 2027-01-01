"""Append pure marker transition code to unused page2, no active entry."""
import re
from hackasm import strip_line
from atlas_writer_marker_native import source,transition_source
BASE='0bccb421036b2ef9544385294ea999be34511da11e172a98c3314a0fbe2a27c1'
OLD,NEW,LAST=12500,5500,12560
def relocate(s):
 out=[];touched=set()
 for line in s.splitlines():
  token=strip_line(line)
  if (m:=re.fullmatch(r'@(\d+)',token)) and OLD<=int(m[1])<=LAST:
   a=int(m[1]);touched.add(a);line=f'@{a-OLD+NEW}'
  out.append(line)
 if not touched:raise ValueError('marker scratch missing')
 return '\n'.join(out)+'\n'
def append_unreachable(m):
 t=[strip_line(s).replace(' ','') for s in m.splitlines() if strip_line(s)]
 if t[-1]!='0;JMP':raise ValueError('page2 fallthrough')
 return m+'\n(WR_MARKER_CODE_START)\n'+relocate(transition_source()+source())+'(WR_MARKER_CODE_END)\n@FAIL\n0;JMP\n'

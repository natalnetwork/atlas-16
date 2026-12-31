"""Quartus 25.1 Standard SV2005 parser regression (actual Map error 10170).
Derived widths must remain non-overridable for both supported capacities.
"""
import re
from pathlib import Path
from review_overlay_qsys_files import balanced
ROOT=Path(__file__).resolve().parents[1]
MODULES={
 "atlas16_top":("OVERLAY_MAX_PAGES",{"OVERLAY_AW":"$clog2(24576+8192*OVERLAY_MAX_PAGES+1)","OVERLAY_PW":"$clog2(OVERLAY_MAX_PAGES+1)","OVERLAY_BW":"$clog2(OVERLAY_MAX_PAGES)"}),
 "atlas_instruction_overlay":("MAX_PAGES",{"ADDR_WIDTH":"$clog2(24576+8192*MAX_PAGES+1)","PAGE_COUNT_WIDTH":"$clog2(MAX_PAGES+1)","BANK_WIDTH":"$clog2(MAX_PAGES)"}),
 "atlas_overlay_transport":("MAX_PAGES",{"ADDR_WIDTH":"$clog2(24576+8192*MAX_PAGES+1)","PAGE_COUNT_WIDTH":"$clog2(MAX_PAGES+1)"})
}
for module,(pages,widths) in MODULES.items():
 src=(ROOT/"Hardware"/(module+".sv")).read_text()
 text=re.sub(r"/\*.*?\*/|//[^\n]*","",src,flags=re.S)
 m=re.search(r"\bmodule\s+"+module+r"\s*#\s*\(",text);assert m
 params,end=balanced(text,m.end()-1)
 assert not re.search(r"\blocalparam\b",params),module+" unsupported parameter header"
 assert re.search(r"\bparameter\s+integer\s+"+pages+r"\s*=\s*4",params),module
 h=re.match(r"\s*\(",text[end:]);assert h
 ports,finish=balanced(text,end+h.end()-1);body=text[finish:]
 for n,f in widths.items():
  assert not re.search(r"\b"+n+r"\b",params+" "+ports),"derived width overridable or undefined: "+n
  assert "["+f+"-1:0]" in ports,(module,n)
  if module=="atlas_instruction_overlay" and n=="ADDR_WIDTH":
   assert "localparam integer ADDR_WIDTH=$clog2(STORE_WORDS+1);" in body
  else:assert "localparam integer "+n+"="+f+";" in body,(module,n)
 print("PASS SV2005-compatible non-overridable overlay widths",module)

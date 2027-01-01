#!/usr/bin/env python3
"""Exact protected source budget and direct collision inventory (read-only)."""
import collections,hashlib,json
import atlas_dos_native_check as native
from test_atlas_protected_app_errors import FONT,FLAGS,profile_source
from hackasm import strip_line
PIN='d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e'

def audit():
 original=native.partition;captured=[]
 def wrap(h,**opts):
  result=original(h,**opts);captured.append((h,opts,result[0]));return result
 native.partition=wrap
 try:
  raw,_,_,report,_=native.build(profile_source(FONT,True),**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 finally:native.partition=original
 assert hashlib.sha256(raw).hexdigest()==PIN and captured[-1][2]==raw
 h,opts,_=captured[-1];frags={'legacy':h,'extra_common':opts['extra_common'],'page0':opts['extra_page'],'page1':opts['extra_monitor'],**{f'page{i+4}':s for i,s in enumerate(opts['extra_pages'])}}
 hits=collections.defaultdict(list)
 for fragment,body in frags.items():
  tokens=[strip_line(s).replace(' ','') for s in body.splitlines() if strip_line(s)];label='?'
  for i,t in enumerate(tokens[:-1]):
   if t.startswith('('):label=t
   if t.startswith('@') and t[1:].isdigit() and 3616<=int(t[1:])<=3839:
    hits[int(t[1:])].append((fragment,label,tokens[i+1]))
 assert len(hits)==179 and sum(map(len,hits.values()))==1930
 assert ('page5','(DOCW_RSP_CRC_COMPARE_NO_CARRY)','D=D-M') in hits[3776]
 assert any('DOS2' in label and 'M' in access for _,label,access in hits[3616])
 occupancy=[report[f'page{i}_words'] for i in range(8)]
 assert occupancy==[7269,7276,3523,7846,2953,6201,7551,6950] and report['common_linked_words']==23746
 print(json.dumps(dict(profile=PIN,common_free=24576-report['common_linked_words'],overlay_free=[8192-n for n in occupancy],legacy_receipt_range=[3616,3839],direct_address_references=len(hits),direct_reference_occurrences=sum(map(len,hits.values())),examples={str(a):hits[a] for a in (3616,3617,3776)},warning='Direct references only, incl. constants; no proof of unused RAM or DDR bank, no allocation'),indent=2))
if __name__=='__main__':audit()

"""Audit exact existing SDK32/Runtime0.39 and source-only fourth page capacity.

No production call gate, no full-ROM integrated DOS ABI or bootable image.
Checks all direct candidate-range literals in the exact source and declared
workspaces. Dynamic indirect bounds still require full linked proof.
"""
import argparse,json
from pathlib import Path
from package_atlas_dir_glob import profile_source,ROM_SHA,FONT_SHA,sha
from build_atlas_os_overlay_candidate import partition
from atlas_instruction_image import pack_image,verify_image,COMMON,PAGE,BASE
from atlas_instruction_linker import collect,compile_segment
from atlas_dos_snapshot import source,RELOCATION,BANK
from hackasm import strip_line
ROOT=Path(__file__).resolve().parents[1]
DIR_SHA='199b24b7ade1f44eb4beabe2a0817a2d80d8035b4e2f489602babbd1ad4df5d0'
# These exact literal uses were reviewed in generated source: scroll
# count, assembler codes, decimal threshold, packed shell response,
# graphics stride and packed run data, frame payload capacity.
EXPECTED=[
 ('TEXT854_SCROLL',3498,'D=A'),
 ('MON_COMP_KEY_4',3264,'D=A'),
 ('MON_COMP_KEY_11',3200,'D=A'),
 ('MON_A_LOOP',3276,'D=D-A'),
 ('SHELL_DIR_NO_MATCH',3333,'D=A'),
 ('GFX_CLIP_YBIT2_DONE',3416,'D=A'),
 ('GFX_RUN_CLEAR',3494,'D=A'),
 ('A3E_UI_SOURCE',3504,'D=D-A'),
 ('ATX3_TEXT_RENDER',3504,'D=D-A'),
 ('A3T_VALID_RECORD',3504,'D=D-A'),
 ('ATX3_GUI_DRAW',3504,'D=D-A'),
 ('AG_VALID_REC',3504,'D=D-A'),
 ('BCFI_DEC_LOOP',3276,'D=D-A'),
 ('BE_VAL_DIGITS',3276,'D=D-A')]
def main(font):
    assert sha(font.read_bytes())==FONT_SHA
    base_source=profile_source(font,False)
    prior,_,_,report,_=partition(base_source,extended=True,monitor_page=True,basic_expr_common=True)
    assert sha(prior)==ROM_SHA and report['published_pages']==3
    dsrc=profile_source(font,True)
    current,meta,labels,report,_=partition(dsrc,extended=True,monitor_page=True,basic_expr_common=True)
    assert sha(current)==DIR_SHA and report['common_linked_words']==23621 and report['published_pages']==3
    t=[strip_line(s) for s in dsrc.splitlines() if strip_line(s)]
    hits=[];last=None
    for i,token in enumerate(t):
        if token.startswith('('):last=token[1:-1]
        elif token.startswith('@') and token[1:].isdigit():
            a=int(token[1:])
            if 3200<=a<=3517:hits.append((last,a,t[i+1]))
    assert hits==EXPECTED,(hits,EXPECTED)
    declared=[(0,3190),(3840,4095),(4096,6143),(6144,6911),(6912,9215),(9216,9998),
              (10000,13699),(13700,14299),(14300,14463),(14752,16383)]
    for a,b in declared:assert b<3200 or a>3517,(a,b)
    # End-bound addresses are not accessed, only scalar comparison constants.
    assert min(RELOCATION.values())==3200 and max(RELOCATION.values())==3518
    # Current explicit bank reservations 208..217, framebuffer ranges
    # below 0x3a300, boot mono at 0..8191; proposed bank 218 is beyond
    # those. No implicit global allocation follows from this review.
    assert BANK==218 and BANK*4096==0xda000
    bank_literals=[];last=None
    for i,x in enumerate(t[:-1]):
        if x.startswith('('):last=x[1:-1]
        elif x in ('@218','@16602'):bank_literals.append((last,x,t[i+1]))
    # Existing two @218 operands are *local RAM218* shell message
    # storage, not external bank selector loads.
    assert bank_literals==[('SHELL_HELP','@218','M=D'),('SHELL_MON_MONITOR','@218','M=D')],bank_literals
    # Capacity proof only: place candidate's isolated relocated fixture
    # at page3 logical origin. Do not introduce any common call gate or
    # write an operational image. Existing physical prefix byte-identical.
    src=source(relocated=True)+'@SNAP_FATAL\n0;JMP\n'
    ins,local=collect(src,COMMON,PAGE)
    raw=compile_segment(ins,local)
    image,m=pack_image(current[:BASE*2],[current[BASE*2:(BASE+PAGE)*2],current[(BASE+PAGE)*2:(BASE+2*PAGE)*2],raw])
    assert image[:len(current)]==current and m['published_pages']==4
    verify_image(image,m,sha(image))
    assert local['META_DISPATCH']==COMMON
    assert 'META_DISPATCH' not in labels
    print(json.dumps({'exact_sdk32':ROM_SHA,'exact_runtime039':DIR_SHA,'reviewed_candidate_ram':[3200,3517],
      'existing_literal_uses_reviewed':len(hits),'candidate_external_bank':BANK,'common_free_words':COMMON-report['common_linked_words'],
      'candidate_fourth_page_words':len(ins),'candidate_fourth_page_free':PAGE-len(ins),
      'unchanged_prior_image_bytes':len(current),'physical_access_allowed':False,'public_entry_bound':False},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);main(p.parse_args().font)

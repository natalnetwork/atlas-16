"""DOS1f3 source-only native staging ROM; no native ready/lease grant."""
from atlas_dos_revoke_compact import components,build as prior
from atlas_instruction_image import sha
from atlas_dos_snapshot import LOW_RELOCATION,CANDIDATE_LAYOUT as L,lease_check
from atlas_dos_snapshot_integration import STATE,COUNT,relocate
from atlas_dos_metadata import check_ne,replace_once
from build_atlas_os_overlay_candidate import partition
BASE_PIN='857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047'
LEASE_MARKER=LOW_RELOCATION[424]
STAGE_ONLY=2
PENDING=3
def page_patch(p):
    old=check_ne(LEASE_MARKER,1,'META_CORRUPT')
    new=check_ne(LEASE_MARKER,STAGE_ONLY,'META_CORRUPT')
    a=p.index('(DOS1D_INIT)\n');b=p.index('(META_CACHE_ENTRY_DONE)\n',a)
    initial=p[a:b]
    if initial.count(old)!=2:raise ValueError('native stage/verify lease anchors')
    initial=initial.replace(old,new)
    published=f'@{COUNT}\nD=M\n@{L["COUNT"]}\nM=D\n@{L["MOUNTED"]}\nM=1\n@2\nD=A\n@{STATE}\nM=D\n'
    pending=f'@{PENDING}\nD=A\n@{STATE}\nM=D\n'
    initial=replace_once(initial,published,pending)
    p=p[:a]+initial+p[b:]
    a=p.index('(SNAP_CAPTURE)\n');b=p.index('(SNAP_CRC)\n',a)
    capture=p[a:b]
    if capture.count(old)!=2:raise ValueError('native capture lease anchors')
    p=p[:a]+capture.replace(old,new)+p[b:]
    # Old native reader/file routines still require ready=2 & marker=1.
    # This profile cannot publish either during capture.
    return p
def build(source):
    base,_,_,_,_=prior(source)
    if sha(base)!=BASE_PIN:raise ValueError('unreviewed DOS1f0 ROM')
    h,c,p,m=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=page_patch(p),extra_monitor=m)

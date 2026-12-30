"""GFX1e: narrow plain Writer view reuse, exact renderer dependency proof."""
import hashlib
from atlas_cursor_overlay import components as prior_components
from atlas_dos_metadata import check_ne,clear,label,replace_once
from build_atlas_os_overlay_candidate import partition
from hackasm import strip_line

IDENTITY=3603
# Exact actual linked renderer and Writer-specific decisions; changing
# dependencies demands review instead of inheriting the old proof.
PINNED_SCOPES={
 ('ATX3_EVENT','ATX3_TEXT_RENDER'):'ca6a4adbe3cf79ade58730cc2e5fbb7b166e4df4f60db22ba1b4a80bb57a2159',
 ('TIMER_ISR','SECTOR_STEP'):'f06930e2ab9b99dc83b433cadc162888702e1954f239143a96a3ccf8044ec7b4',
 ('GFX_NATIVE_PRESENT','GFX_CURSOR_INIT'):'b1fec75db8840bf54fc34377fd65fcf2de3abd77e7389f0fe3b746985d41d844',
 ('SHELL_APP_GUI_DRAW','SHELL_APP_TOGGLE'):'d6f1094498ec564080536654d39377253d48f47777290ec1812583983cb504cd',
 ('SHELL_APP_EVENT','SHELL_APP_EXIT'):'f58c70208119170f37c0196c6e57a0c9e0d1d5eeab07e00ef4217c3a7609ee33',
 ('ATX3_FONT_LOAD','ATX3_GUI_DRAW'):'bd7db9fbe2fdf2fcafef7b5901091683b60449e8d21bc4956f99663745b5bfaf',
 ('ATX3_GUI_DRAW','SHELL_APP_BEGIN'):'701a32b25cae04ef618b979b2d4ab0a47e5ead2b91934a94198184193efccc93',
 ('SHELL_APP_BEGIN','SHELL_APP_LOADED'):'8dbd532fbad365f920d59bc6f792ee7f64918c057b921a4b1fa56ae879af7306',
 ('EDITOR_LEX_VIEW','EDITOR_PLAN_PREP'):'496c7837598403a54112085ee4112626f20acaa41ad8d27d733e1b6ea07a55a6',
 ('WRITER_FONT_POLL','A3E_PUSH_NEXT'):'0bf17a04353b84a5862965a1808db9661a638fa7c676c2044e9f7af3897b61da',
}

def verify_dependencies(h):
    for (a,b),expected in PINNED_SCOPES.items():
        x,y=label(a),label(b)
        if h.count(x)!=1 or h.count(y)!=1 or h.index(x)>=h.index(y):
            raise ValueError('Writer renderer dependency boundary changed: '+a)
        actual=hashlib.sha256(h[h.index(x):h.index(y)].encode()).hexdigest()
        if actual!=expected:
            raise ValueError('Writer renderer dependency changed: '+a)

def components(source):
    h,c,p,m=prior_components(source)
    verify_dependencies(h)
    for body in (h,c,p,m):
        if any(strip_line(x)==f'@{IDENTITY}' for x in body.splitlines()):
            raise ValueError('Writer reuse scratch collision')
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear(IDENTITY)+label('DOS1D_COLD_DONE'))
    # Identity belongs to the receipt, never inferred from the current
    # context alone. Arm is still reached only after successful present
    # (or successful reuse). Font load and alternative producers already
    # revoke receipt state. Keep native Editor, generic views and unknown
    # identities out of Writer optimization.
    p=replace_once(p,label('GFX_REUSE_ARM')+'@3590\nM=0\n',
        label('GFX_REUSE_ARM')+f'@3590\nM=0\n@9905\nD=M\n@{IDENTITY}\nM=D\n')
    p=replace_once(p,label('GR_CONTEXT')+check_ne(9905,0,'GR_RETURN'),
        label('GR_CONTEXT')+f'''@{IDENTITY}
D=M
@9905
D=D-M
@GR_RETURN
D;JNE
@9905
D=M
@WR_CONTEXT_PLAIN
D;JEQ
@2
D=D-A
@GR_RETURN
D;JNE
'''+check_ne(3597,0,'GR_RETURN')+check_ne(14460,0,'GR_RETURN')+label('WR_CONTEXT_PLAIN'))
    # Generic frames still require view=0. Writer requires the proven
    # plain view=1 path; its normal renderer selects page0 for the
    # lexer short-circuit, so only saved page0 may retain the frame.
    p=replace_once(p,'@28674\nD=M\n@AFC_RESTORE\nD;JNE\n',
        f'''@{IDENTITY}
D=M
@WR_COMPARE_VIEW
D;JNE
@28674
D=M
@AFC_RESTORE
D;JNE
@WR_COMPARE_VIEW_OK
0;JMP
(WR_COMPARE_VIEW)
@{IDENTITY}
D=M
@2
D=D-A
@AFC_RESTORE
D;JNE
@28674
D=M
@1
D=D-A
@AFC_RESTORE
D;JNE
(WR_COMPARE_VIEW_OK)
''')
    return h,c,p,m

def build(source):
    h,c,p,m=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)

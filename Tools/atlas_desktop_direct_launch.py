"""AES1d: direct GUI launch/close and explicit native TEXT menu.

Opt-in successor of exact AES1c. Keep existing native verification, backup,
owner revoke, frame presentation and pointer rearm. No browser-side UI logic.
"""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import put,move,call,nonzero,require_range
from atlas_desktop_scene_banked import GUARDS,audit
from atlas_desktop_demo import scene,run_table_draw_asm,streamline_draw_asm,GlyphDraw
from atlas_desktop_missing_app import PHASE,APP,REASON,TEMP
from hackasm import strip_line

# Reserved AES1c word 14109 becomes a trusted desktop-origin app ordinal
# for an in-flight launch/lifetime. It is not a guest-visible API.
ORIGIN_APP=TEMP

def scene_stage(h,p,font):
    old=run_table_draw_asm(scene(font,escape=True,text_runs=True,launcher=True))
    new=run_table_draw_asm(scene(font,escape=True,text_runs=True,launcher=True,direct_menu=True))
    def split(src):
        a=src.index(label('GFX_DEMO_DRAW'))+len(label('GFX_DEMO_DRAW'));b=src.index(label('GFX_RUN_NEXT'))
        body=src[a:b];tokens=[strip_line(s).replace(' ','') for s in body.splitlines() if strip_line(s)]
        limit=int(tokens[10][1:]);end=int(src[b:].splitlines()[3][1:]);assert 4096<end<limit<=6144
        return body,tokens,limit,end,src[b:]
    ob,ot,ol,oe,orr=split(old);nb,nt,nl,ne,nrr=split(new);audit(ot)
    assert (ol,oe)==(5436,4663)
    # Validate exactly bounded fixed writes; no labels/branches or indirect
    # writes in the statically generated literal body after the clear loop.
    prefix=('@4096','D=A','@14097','M=D','(GFX_RUN_CLEAR)','@14097','A=M','M=0','@14097','MD=M+1',f'@{nl}','D=D-A','@GFX_RUN_CLEAR','D;JLT')
    assert tuple(nt[:14])==prefix and tuple(nt[-4:])==('@4096','D=A','@14097','M=D')
    a=d=None;seen={}
    for t in nt[14:-4]:
        if t.startswith('@') and t[1:].isdigit():a=int(t[1:]);assert 0<=a<32768
        elif t in ('D=A','D=!A') and a is not None:d=a if t=='D=A' else ~a&65535
        elif t in ('M=D','M=-1','M=1'):
            assert a is not None and 4096<=a<nl and a not in seen
            v={'M=D':d,'M=-1':65535,'M=1':1}[t];assert v is not None and v!=0;seen[a]=v
        else:raise ValueError('unexpected direct desktop literal instruction '+t)
    # The previously pinned common renderer's exact logic is retained.
    # Only the three static table bounds change (old generator is the oracle).
    replacements={f'@{oe}\n':f'@{ne}\n',f'@{ol-5}\n':f'@{nl-5}\n',f'@{ol}\n':f'@{nl}\n'}
    expected=orr
    for a,b in replacements.items():expected=expected.replace(a,b)
    assert expected==nrr,'unexpected renderer variation'
    i=h.index(label('GFX_RUN_NEXT'));j=h.index(label('GFX_DEMO_DRAW_RESULT'),i);body=h[i:j]
    # Peephole reuses the already biased D in the glyph upper bound.
    actual={f'@{oe}\n':f'@{ne}\n',f'@{ol-5-oe}\n':f'@{nl-5-ne}\n',f'@{ol}\n':f'@{nl}\n'}
    for (a,b),count in zip(actual.items(),(5,1,1)):
        assert body.count(a)==count,(a,body.count(a));body=body.replace(a,b)
    h=h[:i]+body+h[j:]
    p=replace_once(p,ob,nb)
    print('direct scene bounds',ne,nl,'static',len(nt)-18,'writes',len(seen),'total',nl-4096+len(seen))
    return h,p

def transform(h,c,page6,page7,font):
    h,page6=scene_stage(h,page6,font)
    # Desktop escape and old X never return to TEXT. Old X is no longer
    # drawn, and its hit rectangle is a no-action region.
    i=h.index(label('SHELL_DESKTOP_POINTER_POLL'));j=h.index(label('DESKTOP_POINTER_CHECK_ACTIVE'));body=h[i:j];a='@25\nD=M\n@140\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n';h=h[:i]+replace_once(body,a,a.replace('@SHELL_MODE_TEXT','@KEY_POLL'))+h[j:]
    a=label('SHELL_DESKTOP_KEY')+'@25\nD=M\n@140\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n';h=replace_once(h,a,a.replace('@SHELL_MODE_TEXT','@KEY_POLL'))
    a=label('DESKTOP_CURSOR_UPDATED')+'@14071\nD=M\n@KEY_POLL\nD;JEQ\n@14082\nM=D\n@14083\nM=M+1\nD=D-1\n@SHELL_MODE_TEXT\nD;JEQ\n'
    h=replace_once(h,a,a.replace('@SHELL_MODE_TEXT','@KEY_POLL'))
    a=h.index(label('DESKTOP_LAUNCH_EVENT'));b=h.index(label('DESKTOP_EDITOR'));body=h[a:b]
    assert body.count('@DESKTOP_FILES\nD;JEQ\n')==2
    body=body.replace('@DESKTOP_FILES\nD;JEQ\n','@DESKTOP_ALERT_FILES\nD;JEQ\n')
    tail='@DESKTOP_EDITOR\nD;JEQ\n@KEY_POLL\n0;JMP\n';body=replace_once(body,tail,tail.replace('@KEY_POLL\n0;JMP\n','@1\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n@KEY_POLL\n0;JMP\n'))
    h=h[:a]+body+h[b:]
    # Insert independent half-open menu hit before prior static regions.
    a=label('APP_STATIC_HIT')+'@14104\nD=M\n@2\nD=D-A\n@DESKTOP_ALERT_HIT\nD;JEQ\n'
    hit='@14076\nD=M\n@344\nD=D-A\n@DIRECT_HIT_OTHER\nD;JLT\n@110\nD=D-A\n@DIRECT_HIT_OTHER\nD;JGE\n@14077\nD=M\n@DIRECT_HIT_OTHER\nD;JLT\n@26\nD=D-A\n@DIRECT_HIT_OTHER\nD;JGE\n'+put(14079,11)+'@14081\nA=M\n0;JMP\n'+label('DIRECT_HIT_OTHER')
    h=replace_once(h,a,a+hit)
    # Clear the trusted run ordinal on normal desktop entry (not on app
    # frontend change), retain it through the checked app lifetime.
    h=replace_once(h,label('SHELL_DESKTOP'),label('SHELL_DESKTOP')+clear(ORIGIN_APP))
    # Native preflight already performed the exact verified file read. No
    # second lookup or physical text transition is useful for GUI origin.
    a=put(14461,6)+put(14462,1)+jump('SHELL_MODE_TEXT')
    direct=require_range(14461,3,'DESKTOP_PREFLIGHT_ERROR')+'@14461\nD=M\n@DESKTOP_PREFLIGHT_ERROR\nD;JEQ\n'+check_ne(14051,1,'DESKTOP_ALERT_TRAP')+check_ne(14084,1,'DESKTOP_ALERT_TRAP')+'@24709\nD=M\n@DESKTOP_ALERT_TRAP\nD;JGE\n@7\nD=D&A\n@4\nD=D-A\n@DESKTOP_ALERT_TRAP\nD;JNE\n'+move(14461,ORIGIN_APP)+clear(14461,14051,14084)+put(14462,1)+call('GFX_CURSOR_HIDE','DIRECT_APP_CURSOR_HIDDEN',14087)+jump('DESKTOP_PREFLIGHT_NORMAL_RUN')
    c=replace_once(c,a,direct)
    # Only verified GUI origin accepts already-graphics mode; all other
    # normal RUN/RUNGUI entry paths retain original text-mode precondition.
    a='@24709\nD=M\n@SHELL_APP_ERROR\nD;JGE\n@7\nD=D&A\n@SHELL_APP_ERROR\nD;JNE\n@SHELL_APP_LOADED\n'
    b='@24709\nD=M\n@SHELL_APP_ERROR\nD;JGE\n@7\nD=D&A\n@DIRECT_APP_MODE_OK\nD;JEQ\n@4\nD=D-A\n@SHELL_APP_ERROR\nD;JNE\n'+check_ne(14462,1,'SHELL_APP_ERROR')+check_ne(9664,3,'SHELL_APP_ERROR')+require_range(ORIGIN_APP,3,'SHELL_APP_ERROR')+f'@{ORIGIN_APP}\nD=M\n@SHELL_APP_ERROR\nD;JEQ\n'+check_ne(14461,0,'SHELL_APP_ERROR')+check_ne(14051,0,'SHELL_APP_ERROR')+check_ne(14084,0,'SHELL_APP_ERROR')+label('DIRECT_APP_MODE_OK')+'@SHELL_APP_LOADED\n'
    h=replace_once(h,a,b)
    # On a graphics-origin app close, restore hidden console backup while
    # still GRAPHICS; old desktop is drawn/presented via existing path.
    # F1 explicit frontend switches still use the ordinary mode machinery.
    a=label('SHELL_APP_EXIT_SELECT')+clear(3590)+put(3100,1)
    # compact source emits @3100 M=1, not D=1 through helper.
    a=label('SHELL_APP_EXIT_SELECT')+clear(3590)+'@3100\nM=1\n'
    b=a+'@14462\nD=M\n@1\nD=D-A\n@SHELL_APP_MODE_CHECK\nD;JNE\n'+require_range(ORIGIN_APP,3,'SHELL_APP_QUARANTINE')+f'@{ORIGIN_APP}\nD=M\n@SHELL_APP_QUARANTINE\nD;JEQ\n@24709\nD=M\n@SHELL_APP_QUARANTINE\nD;JGE\n@7\nD=D&A\n@SHELL_APP_RESTORE_DIRECT\nD;JEQ\n@4\nD=D-A\n@SHELL_APP_QUARANTINE\nD;JNE\n'+call('GFX_CURSOR_HIDE','DIRECT_APP_EXIT_HIDDEN',14087)+jump('SHELL_APP_RESTORE_DIRECT')
    h=replace_once(h,a,b)
    # Deep ATX failures after owner revoke in direct launch/return: if the
    # visible mode and graphics authority are known, restore interactive
    # desktop and use the native error modal. Never turn uncertain state
    # into apparent success. Explicitly chosen F1 TEXT can recover desktop
    # using the standard full redraw; separate detail is not silently hidden.
    a=label('SHELL_FONT_REQUIRED');h=replace_once(h,a,a+'@14462\nD=M\n@1\nD=D-A\n@SHELL_APP_ERROR\nD;JEQ\n')
    a=label('DOS_OWNER_AFTER_ERROR')
    h=replace_once(h,a,a+'@14462\nD=M\n@1\nD=D-A\n@DIRECT_APP_ERROR\nD;JEQ\n')
    h=replace_once(h,label('SHELL_DESKTOP_OK'),label('SHELL_DESKTOP_OK')+f'@{APP}\nD=M\n@DIRECT_DESKTOP_ERROR_READY\nD;JNE\n')
    c+=label('DIRECT_APP_ERROR')+require_range(ORIGIN_APP,3,'DESKTOP_ALERT_TRAP')+f'@{ORIGIN_APP}\nD=M\n@DESKTOP_ALERT_TRAP\nD;JEQ\n'+move(ORIGIN_APP,APP)+put(REASON,2)+clear(14461,14462,9905,9909,9912,2805,2785,157,158,14172,13619)+check_ne(13747,0,'DESKTOP_ALERT_TRAP')+'@24709\nD=M\n@DESKTOP_ALERT_TRAP\nD;JGE\n@7\nD=D&A\n@SHELL_DESKTOP\nD;JEQ\n@4\nD=D-A\n@DESKTOP_ALERT_TRAP\nD;JNE\n'+put(14051,1)+put(14084,1)+jump('DESKTOP_ALERT_START')
    c+=label('DIRECT_DESKTOP_ERROR_READY')+check_ne(REASON,2,'DESKTOP_ALERT_TRAP')+require_range(APP,3,'DESKTOP_ALERT_TRAP')+jump('DESKTOP_ALERT_START')
    # Files is not a native file manager yet. Honest graphical placeholder.
    c+=label('DESKTOP_ALERT_FILES')+put(APP,5)+put(REASON,3)+jump('DESKTOP_ALERT_START')
    a=f'@{APP}\nD=M\n@DESKTOP_ALERT_TRAP\nD;JLT\n@4\nD=D-A\n@DESKTOP_ALERT_TRAP\nD;JGT\n';page7=replace_once(page7,a,a.replace('@4\n','@5\n'))
    a=f'@{APP}\nD=M\n@4\nD=D-A\n@DA_APP_4\nD;JEQ\n';page7=replace_once(page7,a,a+f'@{APP}\nD=M\n@5\nD=D-A\n@DA_APP_5\nD;JEQ\n')
    page7+=label('DA_APP_5')+call('DA8_DRAW','DA_APP_READY_5',14048)+check_ne(14050,0,'DESKTOP_ALERT_RETURN')+jump('DA_REASON')
    draw=[];x=270
    for ch in 'Files':
        g=font.glyphs[ord(ch)];draw.append(GlyphDraw(x+g.left,218+g.top,g.width,g.height,0,g.rows));x+=g.advance
    page7+=streamline_draw_asm(draw).replace('GFX_DEMO','DA8')+jump('DESKTOP_ALERT_TRAP')
    return h,c,page6,page7

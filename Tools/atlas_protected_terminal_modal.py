"""Opt-in protected Terminal unavailable dialog, same owned scene stage.

No borrowing of the separate PC modal/app fragment. The literal alert
records share the existing immutable scene table and checked file/Writer
exclusion. No new public GUI API, no new physical identity.
"""
from atlas_desktop_demo import Rect,TextRun,scene,run_table_draw_asm
from atlas_dos_metadata import label,replace_once,jump,clear
from atlas_modal_alert_link import put
from hackasm import strip_line

BASE='2d8a2fa020f946ae0a5e46e5035e5d1c6a640357b0f27e258ae673a7ed253953'
PHASE=14104

def modal_commands(font):
 def text(x,y,s,c):
  glyphs=[]
  for ch in s:
   g=font.glyphs[ord(ch)]
   glyphs.append((g.width,g.height,g.left,g.top,g.advance,*g.rows[:g.height]) if any(g.rows) else (0,0,0,0,g.advance))
  return TextRun(x,y,c,tuple(glyphs))
 return [Rect(248,168,364,151,73),Rect(242,162,364,151,0),
         Rect(244,164,360,147,219),Rect(244,164,360,24,10),
         Rect(367,260,120,35,0),Rect(369,262,116,31,182),
         text(254,182,'AtlasOS',255),text(270,218,'Terminal',0),
         text(270,242,'Not available yet.',0),text(417,282,'OK',0)]

def split(src):
 a=src.index(label('GFX_DEMO_DRAW'))+len(label('GFX_DEMO_DRAW'));b=src.index(label('GFX_RUN_NEXT'))
 body=src[a:b];tokens=[strip_line(s).replace(' ','') for s in body.splitlines() if strip_line(s)]
 limit=int(tokens[10][1:]);end=int(src[b:].splitlines()[3][1:]);assert 4096<end<limit<=6144
 prefix=('@4096','D=A','@14097','M=D','(GFX_RUN_CLEAR)','@14097','A=M','M=0','@14097','MD=M+1',f'@{limit}','D=D-A','@GFX_RUN_CLEAR','D;JLT')
 assert tuple(tokens[:14])==prefix and tuple(tokens[-4:])==('@4096','D=A','@14097','M=D')
 a=d=None;seen={}
 for t in tokens[14:-4]:
  if t.startswith('@') and t[1:].isdigit():a=int(t[1:]);assert 0<=a<32768
  elif t in ('D=A','D=!A'):d=a if t=='D=A' else ~a&65535
  elif t in ('M=D','M=-1','M=1'):
   assert a is not None and 4096<=a<limit and a not in seen
   v={'M=D':d,'M=-1':65535,'M=1':1}[t];assert v is not None and v!=0;seen[a]=v
  else:raise ValueError('unexpected literal scene instruction '+t)
 return body,end,limit,src[b:],len(tokens)-18

def transform(h,c,page7,font):
 # All source fragments (including other protected overlays) are checked
 # for scratch use by the caller before entering this transform.
 normal=scene(font,escape=True,text_runs=True,launcher=True,direct_menu=True)
 old=run_table_draw_asm(normal);new=run_table_draw_asm(normal+modal_commands(font))
 ob,oe,ol,orr,oc=split(old);nb,ne,nl,nrr,nc=split(new)
 assert (oe,ol,oc)==(4666,5423,2696) and oe<ne<nl<=6144
 # The same immutable staged table always contains the modal tail. Only
 # its end-of-command branch depends on checked phase. The glyph bounds
 # remain fixed to the complete staged table.
 replacements={f'@{oe}\n':f'@{ne}\n',f'@{ol-5}\n':f'@{nl-5}\n',f'@{ol}\n':f'@{nl}\n'}
 oracle=orr
 for a,b in replacements.items():oracle=oracle.replace(a,b)
 assert oracle==nrr
 a=h.index(label('GFX_RUN_NEXT'));b=h.index(label('GFX_DEMO_DRAW_RESULT'),a);body=h[a:b]
 for (before,after),count in zip({f'@{oe}\n':f'@{ne}\n',f'@{ol-5-oe}\n':f'@{nl-5-ne}\n',f'@{ol}\n':f'@{nl}\n'}.items(),(5,1,1)):
  assert body.count(before)==count;body=body.replace(before,after)
 # Stop normal scene exactly at its own record boundary. The original
 # normal hot draw path does not execute modal pixel commands.
 body=replace_once(body,label('GFX_RUN_NEXT'),label('GFX_RUN_NEXT')+f'@14097\nD=M\n@{oe}\nD=D-A\n@PM_RENDER_NEXT\nD;JNE\n@{PHASE}\nD=M\n@GFX_RUN_OK\nD;JEQ\nD=D-1\n@GFX_RUN_BAD\nD;JNE\n'+label('PM_RENDER_NEXT'))
 h=h[:a]+body+h[b:]
 # Validate phase before any new table writes in the same checked scene
 # page. 2 means a visible modal; no redraw may start in that state.
 page7=replace_once(page7,ob,f'@{PHASE}\nD=M\n@DOS2T_SCENE_TRAP\nD;JLT\nD=D-1\n@DOS2T_SCENE_TRAP\nD;JGT\n'+nb)
 h=replace_once(h,label('SHELL_INIT'),label('SHELL_INIT')+clear(PHASE))
 # Publish visible phase only after present/ACK and cursor initialization.
 # Flush pre-presentation keyboard samples; do not let an old held key
 # dismiss a new popup.
 anchor=label('DESKTOP_CURSOR_ENTRY_READY')
 h=replace_once(h,anchor,anchor+f'@{PHASE}\nD=M\n@PM_VISIBLE_DONE\nD;JEQ\n@{PHASE}\nM=M+1\n@24\nD=M\n@156\nM=D\n'+label('PM_VISIBLE_DONE'))
 # Old scene is still visible on a failed redraw; never silently permit
 # TEXT access or try to undo an uncertain hardware presentation.
 h=replace_once(h,label('GFX_DESKTOP_FAILED'),label('GFX_DESKTOP_FAILED')+clear(PHASE))
 # Modal input shares existing coherent key and pointer event flow
 # (same checked overlay gate), avoiding an additional common page gate.
 a=h.index(label('SHELL_DESKTOP_POINTER_POLL'));b=h.index(label('DESKTOP_POINTER_CHECK_ACTIVE'));body=h[a:b]
 pat='@25\nD=M\n@140\nD=D-A\n@KEY_POLL\nD;JEQ\n'
 body=replace_once(body,pat,f'@{PHASE}\nD=M\n@PM_KEY\nD;JNE\n'+pat)
 h=h[:a]+body+h[b:]
 h=replace_once(h,label('SHELL_DESKTOP_KEY')+pat,label('SHELL_DESKTOP_KEY')+f'@{PHASE}\nD=M\n@PM_KEY\nD;JNE\n'+pat)
 # Branch only on fresh Enter/Escape events; both paths already consumed
 # the actual keyboard sequence, so no repeat from the same press.
 c+=label('PM_KEY')+f'@{PHASE}\nD=M\n@2\nD=D-A\n@KEY_POLL\nD;JNE\n@25\nD=M\n@128\nD=D-A\n@PM_KEY_CLOSE\nD;JEQ\n@12\nD=D-A\n@KEY_POLL\nD;JNE\n'+label('PM_KEY_CLOSE')+'@14082\nM=1\n'+jump('DESKTOP_LAUNCH_EVENT')
 # The first old hit is Text mode. A visible modal replaces *all* hit
 # regions with the OK rectangle, not only the first.
 a=h.index(label('APP_STATIC_HIT'));b=h.index(label('DESKTOP_HIT_NEXT_1'));body=h[a:b]
 h=h[:a]+replace_once(body,label('APP_STATIC_HIT'),label('APP_STATIC_HIT')+f'@{PHASE}\nD=M\n@PM_HIT\nD;JNE\n')+h[b:]
 c+=label('PM_HIT')+clear(14079)+f'@{PHASE}\nD=M\n@2\nD=D-A\n@PM_HIT_RETURN\nD;JNE\n'
 for addr,lo,hi in ((14076,367,487),(14077,260,295)):
  c+=f'@{addr}\nD=M\n@{lo}\nD=D-A\n@PM_HIT_RETURN\nD;JLT\n@{hi-lo}\nD=D-A\n@PM_HIT_RETURN\nD;JGE\n'
 c+='@14079\nM=1\n'+label('PM_HIT_RETURN')+'@14081\nA=M\n0;JMP\n'+jump('FAIL')
 a=h.index(label('DESKTOP_CURSOR_UPDATED'));b=h.index(label('SHELL_DESKTOP'));body=h[a:b]
 body=replace_once(body,'@14083\nM=M+1\nD=D-1\n',f'@14083\nM=M+1\n@{PHASE}\nD=M\n@DESKTOP_LAUNCH_EVENT\nD;JNE\n@14082\nD=M\nD=D-1\n')
 h=h[:a]+body+h[b:]
 a=h.index(label('DESKTOP_LAUNCH_EVENT'));b=h.index(label('DESKTOP_EDITOR'));body=h[a:b]
 body=replace_once(body,label('DESKTOP_LAUNCH_EVENT'),label('DESKTOP_LAUNCH_EVENT')+f'@{PHASE}\nD=M\n@PM_CLOSE\nD;JNE\n')
 # Redirect exactly the two old Terminal action branches in selector
 # event order. Other legacy app/file paths remain untouched.
 assert body.count('@KEY_POLL\nD;JEQ\n')==2
 body=body.replace('@KEY_POLL\nD;JEQ\n','@PM_OPEN\nD;JEQ\n')
 body+=label('PM_CLOSE')+f'@{PHASE}\nD=M\n@2\nD=D-A\n@KEY_POLL\nD;JNE\n@14082\nD=M-1\n@KEY_POLL\nD;JNE\n'+clear(PHASE)+jump('SHELL_DESKTOP')
 body+=label('PM_OPEN')+put(PHASE,1)+jump('SHELL_DESKTOP')
 h=h[:a]+body+h[b:]
 print('protected modal table',oe,ne,nl,'stage instructions',oc,nc,flush=True)
 return h,c,page7

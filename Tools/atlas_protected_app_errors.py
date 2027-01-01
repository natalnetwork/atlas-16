"""Opt-in per-application native message box after checked launch failure.

The immutable scene table contains alternative literal title/reason records.
No executable input can choose a record address. Only fixed checked ordinals
select one branch; table bounds and the existing staging owner remain intact.
"""
from atlas_protected_terminal_modal import split,modal_commands,PHASE
from atlas_protected_direct_launch import ORIGIN,origin_guard,TRAP
from atlas_desktop_demo import Rect,TextRun,scene,run_table_draw_asm
from atlas_dos_metadata import label,replace_once,check_ne,jump,clear
from atlas_modal_alert_link import put,require_range,nonzero

BASE='d44a49fba54e5fa95ba8e7c393b734142a29fdae22aa4340a86b208df9e6ce23'
KIND,REASON=14105,14106
NAMES=('Terminal','Files','Editor','Writer','Calc')
REASONS=('Not available yet.','Application not found.','Could not read or load.')
STAGE_TRAP='DOS2T_SCENE_TRAP'

def valid(addr,hi,fail):
 return require_range(addr,hi,fail)+f'@{addr}\nD=M\n@{fail}\nD;JEQ\n'

def choose(addr,starts,tag):
 s=''
 for i,p in enumerate(starts,1):
  s+=f'@{addr}\nD=M\n@{i}\nD=D-A\n@PE_{tag}_{i}\nD;JEQ\n'
 s+=jump('GFX_RUN_BAD')
 for i,p in enumerate(starts,1):
  s+=label(f'PE_{tag}_{i}')+put(14097,p)+jump('PM_RENDER_NEXT')
 return s

def transform(h,c,page7,font):
 normal=scene(font,escape=True,text_runs=True,launcher=True,direct_menu=True)
 old_modal=modal_commands(font)
 def text(x,y,s,color):
  glyphs=[]
  for ch in s:
   g=font.glyphs[ord(ch)];glyphs.append((g.width,g.height,g.left,g.top,g.advance,*g.rows[:g.height]) if any(g.rows) else (0,0,0,0,g.advance))
  return TextRun(x,y,color,tuple(glyphs))
 titles=[text(270,218,n,0) for n in NAMES];reasons=[text(270,242,n,0) for n in REASONS]
 chrome=old_modal[:7];ok=old_modal[-1:];new_modal=chrome+titles+reasons+ok
 ob,oe,ol,orr,oc=split(run_table_draw_asm(normal+old_modal));nb,ne,nl,nrr,nc=split(run_table_draw_asm(normal+new_modal))
 assert (oe,ol,oc)==(4757,5576,3004) and ne<nl<=6144
 oracle=orr
 for a,b in ((oe,ne),(ol-5,nl-5),(ol,nl)):oracle=oracle.replace(f'@{a}\n',f'@{b}\n')
 assert oracle==nrr
 size=lambda cmd:6 if isinstance(cmd,Rect) else 5+len(cmd.glyphs)
 normal_end=4096+sum(map(size,normal));assert normal_end==4666
 pos=normal_end+sum(map(size,chrome));title_starts=[];reason_starts=[]
 for cmd in titles:title_starts.append(pos);pos+=size(cmd)
 for cmd in reasons:reason_starts.append(pos);pos+=size(cmd)
 ok_start=pos;assert ok_start+sum(map(size,ok))==ne
 # Existing normal, chrome and OK record bounds unchanged except full
 # table end and fixed glyph window. Each branch enters renderer only at
 # the selected literal start, then skips the unselected variants.
 a=h.index(label('GFX_RUN_NEXT'));b=h.index(label('GFX_DEMO_DRAW_RESULT'),a);body=h[a:b]
 for (before,after),count in zip({f'@{oe}\n':f'@{ne}\n',f'@{ol-5-oe}\n':f'@{nl-5-ne}\n',f'@{ol}\n':f'@{nl}\n'}.items(),(5,1,1)):
  assert body.count(before)==count;body=body.replace(before,after)
 a0=label('GFX_RUN_NEXT')+f'@14097\nD=M\n@{normal_end}\nD=D-A\n@PM_RENDER_NEXT\nD;JNE\n@{PHASE}\nD=M\n@GFX_RUN_OK\nD;JEQ\nD=D-1\n@GFX_RUN_BAD\nD;JNE\n'+label('PM_RENDER_NEXT')
 route=label('GFX_RUN_NEXT')+f'@14097\nD=M\n@{normal_end}\nD=D-A\n@PM_RENDER_NEXT\nD;JLT\n@PE_MODAL_RECORD\nD;JGT\n@{PHASE}\nD=M\n@GFX_RUN_OK\nD;JEQ\nD=D-1\n@GFX_RUN_BAD\nD;JNE\n'+jump('PM_RENDER_NEXT')
 route+=label('PE_MODAL_RECORD')+f'@14097\nD=M\n@{title_starts[0]}\nD=D-A\n@PE_TITLE\nD;JEQ\n'
 for p in title_starts[1:]+reason_starts[:1]:route+=f'@14097\nD=M\n@{p}\nD=D-A\n@PE_REASON\nD;JEQ\n'
 for p in reason_starts[1:]+[ok_start]:route+=f'@14097\nD=M\n@{p}\nD=D-A\n@PE_OK\nD;JEQ\n'
 route+=jump('PM_RENDER_NEXT')+label('PE_TITLE')+choose(KIND,title_starts,'TITLE')+label('PE_REASON')+choose(REASON,reason_starts,'WHY')+label('PE_OK')+put(14097,ok_start)+jump('PM_RENDER_NEXT')+label('PM_RENDER_NEXT')
 body=replace_once(body,a0,route);h=h[:a]+body+h[b:]
 old_guard=f'@{PHASE}\nD=M\n@{STAGE_TRAP}\nD;JLT\nD=D-1\n@{STAGE_TRAP}\nD;JGT\n'
 guard=old_guard+f'@{PHASE}\nD=M\n@PE_STAGE_MODAL\nD;JNE\n'+nonzero((KIND,REASON),STAGE_TRAP)+jump('PE_STAGE_LITERAL')+label('PE_STAGE_MODAL')+valid(KIND,5,STAGE_TRAP)+valid(REASON,3,STAGE_TRAP)+f'@{KIND}\nD=M\n@2\nD=D-A\n@PE_STAGE_APP\nD;JGT\n'+check_ne(REASON,1,STAGE_TRAP)+jump('PE_STAGE_LITERAL')+label('PE_STAGE_APP')+f'@{REASON}\nD=M-1\n@{STAGE_TRAP}\nD;JEQ\n'+label('PE_STAGE_LITERAL')
 page7=replace_once(page7,old_guard+ob,guard+nb)
 h=replace_once(h,label('SHELL_INIT'),label('SHELL_INIT')+clear(KIND,REASON))
 h=replace_once(h,label('GFX_DESKTOP_FAILED'),label('GFX_DESKTOP_FAILED')+clear(KIND,REASON))
 h=replace_once(h,clear(PHASE)+jump('SHELL_DESKTOP'),clear(PHASE,KIND,REASON)+jump('SHELL_DESKTOP'))
 h=replace_once(h,label('PM_OPEN')+put(PHASE,1),label('PM_OPEN')+put(KIND,1)+put(REASON,1)+put(PHASE,1))
 h=replace_once(h,label('DESKTOP_FILES')+'@4\nD=A\n',label('DESKTOP_FILES')+put(KIND,2)+put(REASON,1)+put(PHASE,1)+jump('SHELL_DESKTOP'))
 # Existing successful prerequisite continuations bypass START_OUTPUT;
 # normal text requests and Writer's private font-return remain distinct.
 anchor=label('SHELL_START_OUTPUT')+'@14460\nD=M\n@WRITER_FONT_RETURN\nD;JNE\n'
 h=replace_once(h,anchor,anchor+f'@{ORIGIN}\nD=M\n@PE_APP_ERROR\nD;JNE\n')
 c+=label('PE_APP_ERROR')+origin_guard(TRAP)+valid(14462,2,TRAP)+check_ne(PHASE,0,TRAP)+nonzero((KIND,REASON,3610,3614,3615,13747,3659,9926,3526),TRAP)
 # Failure from exact app lookup (=3) plus not-found status (=9) is
 # distinct from an absent font, I/O error or malformed ATX executable.
 c+=f'@{ORIGIN}\nD=M\n@2\nD=D+A\n@{KIND}\nM=D\n'+put(REASON,3)
 c+=f'@9664\nD=M\n@3\nD=D-A\n@PE_APP_ERROR_CLEAR\nD;JNE\n@188\nD=M\n@9\nD=D-A\n@PE_APP_ERROR_CLEAR\nD;JNE\n'+put(REASON,2)+label('PE_APP_ERROR_CLEAR')
 c+=clear(14461,14462,9905,9909,9912,2805,2785,157,158,14172,13619)+f'@24709\nD=M\n@{TRAP}\nD;JGE\n@7\nD=D&A\n@PE_APP_ERROR_SHOW\nD;JEQ\n@4\nD=D-A\n@{TRAP}\nD;JNE\n'+label('PE_APP_ERROR_SHOW')+put(PHASE,1)+jump('SHELL_DESKTOP')
 print('protected app errors bounds',ne,nl,'stage instructions',oc,nc,flush=True)
 return h,c,page7

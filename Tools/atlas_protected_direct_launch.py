"""Opt-in direct GUI launch on exact protected Document ROM.

Existing verified file reader and owner issue/revoke paths are retained.
The source-only experiment keeps the legacy TEXT shell and separate
explicit app F1 frontend behavior. Failure dialogs are completed below
rather than trusting a browser mode switch.
"""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import put,require_range,call

BASE='7448cdc39d974954eb702bc203f56a09518aaef5603af1a45326b5b19fb6c838'
ORIGIN=14109
TRAP='PD_LAUNCH_TRAP'

def origin_guard(fail):
 return require_range(ORIGIN,3,fail)+f'@{ORIGIN}\nD=M\n@{fail}\nD;JEQ\n'
def graph_guard(fail):
 return f'@24709\nD=M\n@{fail}\nD;JGE\n@7\nD=D&A\n@4\nD=D-A\n@{fail}\nD;JNE\n'

def transform(h,c):
 # Old GUI launch remains tied to the same fixed app name/ordinal; mount
 # and font prerequisites are allowed from an interactive GRAPHICS desktop.
 old=label('DESKTOP_LAUNCH_BEGIN')+'@14461\nM=D\n@SHELL_MODE_TEXT\n0;JMP\n'
 new=label('DESKTOP_LAUNCH_BEGIN')+'@14461\nM=D\n@4\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n'
 new+=require_range(14461,3,TRAP)+'@14461\nD=M\n@'+TRAP+'\nD;JEQ\n'+check_ne(ORIGIN,0,TRAP)+check_ne(14104,0,TRAP)
 new+=check_ne(14051,1,TRAP)+check_ne(14084,1,TRAP)+graph_guard(TRAP)
 new+='@14461\nD=M\n@'+str(ORIGIN)+'\nM=D\n'+put(14462,2)+jump('DESKTOP_LAUNCH_CONTINUE')
 h=replace_once(h,old,new)
 for name in ('EDIT','WRITER','CALC'):
  a=label('DESKTOP_LAUNCH_'+name)+'@14461\nM=0\n@14462\nM=1\n'
  h=replace_once(h,a,a.replace('@14462\nM=1\n','@14462\nM=1\nM=M+1\n'))
 # Cold init and normal desktop redraw revoke the old origin. An app's
 # own F1 transition does not take this entry and retains its origin.
 h=replace_once(h,label('SHELL_INIT'),label('SHELL_INIT')+clear(ORIGIN))
 h=replace_once(h,label('SHELL_DESKTOP'),label('SHELL_DESKTOP')+clear(ORIGIN))
 # Trusted native verified file read is the only preflight success.
 # FONT requests (9664=2) continue the existing path, not app admission.
 a=label('SHELL_RUN_START')
 h=replace_once(h,a,a+'@14462\nD=M\n@2\nD=D-A\n@PD_FILE_READY\nD;JEQ\n'+label('PD_RUN_NORMAL'))
 c+=label('PD_FILE_READY')+'@9664\nD=M\n@3\nD=D-A\n@PD_RUN_NORMAL\nD;JNE\n'
 c+=origin_guard(TRAP)+check_ne(44,12,TRAP)+check_ne(14461,0,TRAP)+check_ne(14051,1,TRAP)+check_ne(14084,1,TRAP)+check_ne(14104,0,TRAP)+graph_guard(TRAP)
 c+='@131\nD=M\n@28\nD=D-A\n@SHELL_APP_ERROR\nD;JLT\n@131\nD=M\n@4096\nD=D-A\n@SHELL_APP_ERROR\nD;JGT\n'
 c+=check_ne(4096,21569,'SHELL_APP_ERROR')+check_ne(4097,13144,'SHELL_APP_ERROR')
 c+=put(14462,1)+clear(14051,14084)+call('GFX_CURSOR_HIDE','PD_APP_CURSOR_HIDDEN',14087)+jump('PD_RUN_NORMAL')
 # Original full native loader and owner revoke/issue remain, including
 # preexisting exact file size/checksum validation. Accept a non-text
 # mode only at the retained direct-GUI origin with verified app type.
 old='@24709\nD=M\n@SHELL_APP_ERROR\nD;JGE\n@7\nD=D&A\n@SHELL_APP_ERROR\nD;JNE\n@SHELL_APP_LOADED\n'
 new='@24709\nD=M\n@SHELL_APP_ERROR\nD;JGE\n@7\nD=D&A\n@PD_APP_MODE_OK\nD;JEQ\n@4\nD=D-A\n@SHELL_APP_ERROR\nD;JNE\n'
 new+=origin_guard('SHELL_APP_ERROR')+check_ne(14462,1,'SHELL_APP_ERROR')+check_ne(9664,3,'SHELL_APP_ERROR')+check_ne(14051,0,'SHELL_APP_ERROR')+check_ne(14084,0,'SHELL_APP_ERROR')+label('PD_APP_MODE_OK')+'@SHELL_APP_LOADED\n'
 h=replace_once(h,old,new)
 # Close a verified direct-origin app by restoring its hidden console
 # backup. Do not emit a mode-zero request merely to restore RAM.
 a=label('SHELL_APP_EXIT_SELECT')+clear(3590)+'@3100\nM=1\n'
 b=a+f'@{ORIGIN}\nD=M\n@SHELL_APP_MODE_CHECK\nD;JEQ\n'+origin_guard('SHELL_APP_QUARANTINE')+check_ne(14462,1,'SHELL_APP_QUARANTINE')
 b+='@24709\nD=M\n@SHELL_APP_QUARANTINE\nD;JGE\n@7\nD=D&A\n@SHELL_APP_RESTORE_DIRECT\nD;JEQ\n@4\nD=D-A\n@SHELL_APP_QUARANTINE\nD;JNE\n'+call('GFX_CURSOR_HIDE','PD_EXIT_HIDDEN',14087)+jump('SHELL_APP_RESTORE_DIRECT')
 h=replace_once(h,a,b)
 c+=label(TRAP)+clear(13744)+put(13747,1)+label('PD_LAUNCH_STOP')+jump('PD_LAUNCH_STOP')
 return h,c

#!/usr/bin/env python3
"""Direct native GUI admission rejects malformed state before app mutation."""
from test_atlas_protected_direct_launch import Native,FONT,FLAGS,profile_source,build_rom,editor_image,encode_font,import_font
from atlasfs import build_image


def test():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,_,_=build_rom(profile_source(FONT,True),**flags)
 font=import_font(FONT,size=14,codepoints=range(32,127));image=editor_image();disk=build_image({'EDIT.ATX':image,'ATLAS.FNT':encode_font(font)})
 def base():
  m=Native(raw,l,disk,font);m.mode=True;m.ram[9664]=3;m.ram[14109]=1;m.ram[44]=12;m.ram[14051]=m.ram[14084]=1;m.ram[14462]=2
  m.ram[131]=len(image);m.ram[4096:4098]=[21569,13144]
  return m
 # Every condition except verified magic and valid length must trap
 # without changing frame, app lifetime, sector or mode. An invalid
 # executable instead enters the normal checked error/revoke path.
 guards=[(14109,0),(14109,4),(14109,65535),(44,11),(14461,1),(14051,0),(14084,0),(14104,2)]
 for addr,v in guards+[(None,None)]:
  m=base()
  if addr is None:m.mode=False
  else:m.ram[addr]=v
  before=(m.ram[2785],m.ram[3610],m.ram[4096:6144],list(m.mode_requests),dict(m.writes),list(m.requests),m.ram[14462])
  assert m.advance('PD_FILE_READY',('PD_LAUNCH_STOP','PD_RUN_NORMAL','SHELL_APP_ERROR'))=='PD_LAUNCH_STOP',(addr,v)
  assert m.ram[13747]==1 and before==(m.ram[2785],m.ram[3610],m.ram[4096:6144],m.mode_requests,m.writes,m.requests,m.ram[14462])
 for addr,v in ((131,0),(131,27),(131,4097),(4096,0),(4097,0)):
  m=base();m.ram[addr]=v
  assert m.advance('PD_FILE_READY',('PD_LAUNCH_STOP','PD_RUN_NORMAL','SHELL_APP_ERROR'))=='SHELL_APP_ERROR',(addr,v)
  assert m.ram[2785]==m.ram[3610]==0 and not m.mode_requests and not m.requests and not m.writes
 # Failure dialogs must not clear an outstanding owner/scene/banked-file
 # state to make an uncertain operation look like a normal missing app.
 count=0
 for addr in (14104,14105,14106,3610,3614,3615,13747,3659,9926,3526):
  m=base();m.ram[addr]=1
  prior=(m.ram[addr],m.ram[2785],m.ram[3610],m.ram[4096:6144],m.ram[14462])
  assert m.advance('PE_APP_ERROR',('PD_LAUNCH_STOP','SHELL_DESKTOP'))=='PD_LAUNCH_STOP',addr
  assert prior==(m.ram[addr],m.ram[2785],m.ram[3610],m.ram[4096:6144],m.ram[14462]);assert not m.mode_requests and not m.requests and not m.writes
  count+=1
 print('PASS',len(guards)+1,'invalid launch guards, 5 invalid executable guards,',count,'uncertain failure states preserved')
if __name__=='__main__':test()

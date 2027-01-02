"""Single dual-mode DRAW block: actual native guest and rollback."""
import sys
from atlas_app import AppMachine,AppError,TEXT,GUI,START,MODE,KEY,decode
from test_atx3_native_event import Native,assembled,STATUS,ROOT
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError
SHARED="""APP BOTH
DIM X
DIM Y
ON KEY
 X=X+1
ENDON
DRAW BOTH
 IF DISPLAYMODE()=GUI THEN
  Y=20
  BUTTON 8,40,50,20,1,"Go"
 ELSE
  Y=2
 ENDIF
 LABEL 1,Y,X
ENDDRAW
"""
SPLIT=SHARED.replace('DRAW BOTH\n IF DISPLAYMODE()=GUI THEN\n  Y=20\n  BUTTON 8,40,50,20,1,"Go"\n ELSE\n  Y=2\n ENDIF\n LABEL 1,Y,X\nENDDRAW','DRAW TEXT\n Y=2\n LABEL 1,Y,X\nENDDRAW\nDRAW GUI\n Y=20\n BUTTON 8,40,50,20,1,"Go"\n LABEL 1,Y,X\nENDDRAW')
def run_cases(rom,labels,factory=Native):
 a=AppMachine(compile_app(SHARED),TEXT);n=factory(rom,labels,compile_app(SHARED));n.event(START,TEXT,0,1,a)
 assert a.frame.labels[0].text=='0' and a.frame.labels[0].y==2 and not a.frame.buttons
 for k,v in ((KEY,65),(MODE,GUI),(KEY,65),(MODE,TEXT)):
  if k==KEY:a.key(v)
  else:a.switch(v)
  n.event(k,v if k==MODE else a.frame.mode,0 if k==MODE else v,1,a)
 assert a.frame.labels[0].text=='2' and a.frame.labels[0].y==2
 assert len(compile_app(SHARED))<len(compile_app(SPLIT))
 for src in (SHARED.replace('APP BOTH','APP GUI'),SHARED+'DRAW TEXT\nENDDRAW\n',SHARED+'DRAW GUI\nENDDRAW\n'):
  try:compile_app(src)
  except BasicError:pass
  else:raise AssertionError('invalid DRAW BOTH accepted')
 bad='APP BOTH\nDRAW BOTH\nBUTTON 1,1,20,20,1,"bad"\nENDDRAW\n'
 raw=compile_app(bad);a=AppMachine(raw,GUI);n=factory(rom,labels,raw);n.event(START,GUI,0,1,a)
 old=a.frame
 try:a.switch(TEXT)
 except AppError as e:code=STATUS[e.code]
 else:raise AssertionError('TEXT button accepted')
 assert a.frame==old
 n.event(MODE,TEXT,0,code)
 print('PASS shared DRAW BOTH actual native UI and invalid-mode rollback; ATX instructions', (len(compile_app(SPLIT))-24)//4,'->',(len(compile_app(SHARED))-24)//4)
if __name__=='__main__':run_cases(*assembled())

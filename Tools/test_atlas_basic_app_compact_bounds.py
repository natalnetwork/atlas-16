"""Opt-in compact array/string guards: identical frames and rollback on actual guest."""
import sys,struct
from pathlib import Path
from atlas_app import AppMachine,AppError,TEXT,GUI,START,KEY,MODE,decode
from test_atx3_native_event import Native,assembled,STATUS,ROOT
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app
SOURCE="""APP BOTH
DIM A(4)
DIM I
DIM N
DIM S$(4)
ON START
 A(0)=5
 A(3)=42
 S$="ABCD"
ENDON
ON KEY
 I=EVENTVALUE()
 IF I=88 THEN
  I=65535
 ENDIF
 IF I=89 THEN
  I=32768
 ENDIF
 IF I=90 THEN
  S$=CHR$(127)
 ELSE
  IF I>=48 THEN
   IF I<=57 THEN
    I=I-48
   ENDIF
  ENDIF
  N=A(I)
  A(I)=N+1
 ENDIF
ENDON
DRAW TEXT
 LABEL 0,0,A(0)
 LABEL 0,1,A(3)
 LABEL 0,2,S$
ENDDRAW
DRAW GUI
 LABEL 0,0,A(0)
 LABEL 0,20,A(3)
 LABEL 0,40,S$
ENDDRAW
"""
BUFFER="""APP BOTH
DIM BUF(4)
DIM N
DIM I
ON START
 FOR I=0 TO 3
  BUF(I)=65+I
 NEXT I
 N=4
ENDON
ON KEY
 N=EVENTVALUE()-48
 IF EVENTVALUE()=88 THEN
  N=65535
 ENDIF
ENDON
DRAW TEXT
 LABELBUF 0,0,BUF,N
ENDDRAW
DRAW GUI
 LABELBUF 0,0,BUF,N
ENDDRAW
"""
def run_cases(rom,labels,factory=Native):
 metrics=[]
 for compact in (False,True):
  raw=compile_app(SOURCE,compact_bounds=compact);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.event(START,TEXT,0,1,a)
  results=[]
  for k,v in ((KEY,48),(KEY,51),(KEY,52),(KEY,88),(KEY,89),(KEY,90),(MODE,GUI),(KEY,51),(MODE,TEXT)):
   try:
    if k==KEY:a.key(v)
    else:a.switch(v)
   except AppError as e:code=STATUS[e.code];oracle=None
   else:code=1;oracle=a
   ticks=n.event(k,v if k==MODE else a.frame.mode,0 if k==MODE else v,code,oracle)
   results.append((code,a.frame,ticks))
  metrics.append((raw,results))
 assert [x[:2] for x in metrics[0][1]]==[x[:2] for x in metrics[1][1]]
 a,b=metrics
 assert len(b[0])<len(a[0])
 assert b[1][0][2]<a[1][0][2] and b[1][1][2]<a[1][1][2]
 print("PASS compact bounds actual guest:",(len(a[0])-24)//4,"->",(len(b[0])-24)//4,"ATX3 instructions;",sum(x[2] for x in a[1]),"->",sum(x[2] for x in b[1]),"native steps")
 buffers=[]
 for compact in (False,True):
  raw=compile_app(BUFFER,compact_bounds=compact);m=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.event(START,TEXT,0,1,m)
  rows=[]
  for v in (48,52,53,88,49):
   try:m.key(v)
   except AppError as e:code=STATUS[e.code];oracle=None
   else:code=1;oracle=m
   n.event(KEY,TEXT,v,code,oracle);rows.append((code,m.frame.labels[0].text))
  buffers.append(rows)
 assert buffers[0]==buffers[1]==[(1,''),(1,'ABCD'),(6,'ABCD'),(6,'ABCD'),(1,'A')]
 print('PASS compact inclusive zero/max buffer lengths and failed range rollback')
def legacy():
 from atlas_basic_app_010 import compile_app as old
 count=0
 for file in sorted((ROOT/'Software/sdk').glob('*.BAS')):
  source=file.read_text()
  if file.name=='SHEET.BAS' or not any(line.strip().upper().startswith('APP ') for line in source.splitlines()):continue
  try:before=old(source)
  except ValueError:
   try:compile_app(source)
   except ValueError:continue
   raise AssertionError(file)
  assert compile_app(source)==before,file
  count+=1
 assert count==12
 try:compile_app(SOURCE,compact_bounds=1)
 except ValueError:pass
 else:raise AssertionError('non-boolean option accepted')
 print('PASS twelve previous SDK App programs byte-identical, strict opt-in')
if __name__=='__main__':run_cases(*assembled());legacy()

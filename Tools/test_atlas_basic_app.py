"""Atlas BASIC app compiler: source to real ATX3 and native guest contract."""
from pathlib import Path
import tempfile,sys,subprocess,random
from atlas_app import AppMachine,AppError,decode,TEXT,GUI,BOTH,START,KEY,ACTION,MODE
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic_app import compile_app,BasicError

COUNTER=(ROOT/"Software/sdk/COUNTER.BAS").read_text()
BUFFER="""APP BOTH
DIM BUF(8)
DIM N
DIM I
ON START
  N=4
  FOR I=0 TO N-1
    BUF(I)=65+I
  NEXT I
ENDON
ON KEY
  IF EVENTVALUE() = 88 THEN
    BUF(8)=90
  ELSE
    BUF(1)=EVENTVALUE()
  ENDIF
ENDON
DRAW TEXT
  LABELBUF 1,1,BUF,N
  TEXTVIEW 1,2,20,5,BUF,N,0
ENDDRAW
DRAW GUI
  LABEL 0,0,"Array-backed document"
  TEXTVIEW 10,20,200,100,BUF,N,0
ENDDRAW
"""
ARITH="""APP TEXT
DIM X
DIM I
DIM J
DIM S
ON START
 X = 32768
 S=0
 FOR I=-2 TO 2
   FOR J=1 TO 3
     S=S+I*J
   NEXT J
 NEXT I
 WHILE S<5
   S=S+1
 WEND
ENDON
DRAW TEXT
 LABEL 0,0,X
 LABELU 0,1,65535
 LABEL 0,2,S
 LABEL 0,3,-2*3+1
 LABELU 0,4,(65535*65535)
 LABELU 0,5,NOT 0 AND 3 XOR 1 OR 8
ENDDRAW
"""
INVALID=[
    "APP BOTH\nDRAW TEXT\nENDDRAW", "APP TEXT\nDRAW GUI\nENDDRAW",
    "APP TEXT\nDIM X\nDIM x\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDRAW TEXT\nLABEL 0,0,Y\nENDDRAW",
    "APP TEXT\nDRAW TEXT\nBUTTON 0,0,1,1,1,\"x\"\nENDDRAW",
    "APP TEXT\nON ACTION\nENDON\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDRAW TEXT\nLABEL 0,0,\"Ä\"\nENDDRAW",
    "APP TEXT\nDIM X(0)\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDIM X(2048)\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDIM X\nON START\nFOR X=0 TO 2\nNEXT Y\nENDON\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDIM X\nON START\nIF X THEN\nX=1\nENDON\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDIM X\nON START\nLABEL 0,0,\"x\"\nENDON\nDRAW TEXT\nENDDRAW",
    "APP GUI\nDRAW GUI\nTEXTVIEW 0,0,1,1,\"x\"\nENDDRAW",
    "APP TEXT\nON START\nENDON\nON START\nENDON\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDRAW TEXT\nLABEL 0,0,1/\nENDDRAW",
    "APP TEXT\nDIM X\nON START\nX=65536\nENDON\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDIM KEY\nDRAW TEXT\nENDDRAW",
    "APP TEXT\nDRAW TEXT\nLABEL 0,0,\""+'A'*81+"\"\nENDDRAW",
]
def run_basic_cases(rom,labels,factory=Native):
    count=cycles=0
    def make(source,mode):
        nonlocal count,cycles
        raw=compile_app(source);a=AppMachine(raw,mode);n=factory(rom,labels,raw)
        cycles+=n.event(START,mode,0,1,a);count+=1
        return n,a
    def event(n,a,k,v):
        nonlocal count,cycles
        try:
            if k==KEY:a.key(v)
            elif k==ACTION:a.action(v)
            elif k==MODE:a.switch(v)
            else:raise AssertionError(k)
        except AppError as e:want=STATUS[e.code];o=None
        else:want=1;o=a
        mode=v if k==MODE else a.frame.mode
        cycles+=n.event(k,mode,0 if k==MODE else v,want,o);count+=1
    n,a=make(COUNTER,TEXT)
    assert a.frame.labels[-1].text=="0"
    event(n,a,KEY,43);assert a.frame.labels[-1].text=="1"
    event(n,a,MODE,GUI);assert a.frame.labels[-1].text=="1"
    event(n,a,ACTION,1);assert a.frame.labels[-1].text=="2"
    event(n,a,ACTION,3);assert a.frame.labels[-1].text=="2"
    event(n,a,ACTION,2);event(n,a,MODE,TEXT);assert a.frame.labels[-1].text=="1"
    event(n,a,KEY,45);event(n,a,KEY,45);assert a.frame.labels[-1].text=="-1"
    n,a=make(BUFFER,TEXT);assert a.frame.view.text=="ABCD"
    event(n,a,KEY,90);assert a.frame.view.text=="AZCD"
    event(n,a,KEY,88);assert a.frame.view.text=="AZCD"
    event(n,a,MODE,GUI);assert a.frame.view.text=="AZCD"
    n,a=make(ARITH,TEXT)
    assert [l.text for l in a.frame.labels]==["-32768","65535","5","-5","1","10"]
    # FOR upper bound frozen and no increment beyond signed +32767; empty
    # descending range executes zero times, including signed minimum.
    src="""APP TEXT
DIM I
DIM B
DIM C
ON START
 B=32767
 FOR I=32766 TO B
   C=C+1
   B=0
 NEXT I
 FOR I=1 TO -32768
   C=99
 NEXT I
ENDON
DRAW TEXT
 LABEL 0,0,C
 LABEL 0,1,I
ENDDRAW
"""
    n,a=make(src,TEXT);assert [v.text for v in a.frame.labels]==["2","1"]
    # Explicit STEP bounds and direction are frozen; signed overflow
    # must exit without changing the last actual loop value.
    src="""APP TEXT
DIM I
DIM J
DIM S
DIM T
DIM N
ON START
 T=-2
 FOR I=5 TO 1 STEP T
   S=S+I
   T=1
 NEXT I
 FOR J=-32767 TO -32768 STEP -2
   N=N+1
 NEXT J
 FOR I=32766 TO 32767 STEP 3
   N=N+1
 NEXT I
 FOR I=1 TO 5 STEP -1
   S=99
 NEXT I
ENDON
DRAW TEXT
 LABEL 0,0,S
 LABEL 0,1,N
 LABEL 0,2,J
 LABEL 0,3,I
ENDDRAW
"""
    n,a=make(src,TEXT);assert [v.text for v in a.frame.labels]==["9","2","-32767","1"]
    src="""APP BOTH
DIM I
DIM J
DIM S
DIM T
ON START
 FOR I=1 TO 6 STEP 2
   FOR J=4 TO 0 STEP -2
     S=S+I+J
   NEXT J
 NEXT I
ENDON
ON KEY
 T=1
 FOR I=1 TO 2 STEP EVENTVALUE()-88
   T=2
 NEXT I
ENDON
DRAW TEXT
 LABEL 0,0,S
 LABEL 0,1,T
ENDDRAW
DRAW GUI
 LABEL 0,0,S
 LABEL 0,20,T
ENDDRAW
"""
    n,a=make(src,TEXT);assert [v.text for v in a.frame.labels]==["45","0"]
    event(n,a,KEY,88);assert [v.text for v in a.frame.labels]==["45","0"]
    event(n,a,MODE,GUI);assert [v.text for v in a.frame.labels]==["45","0"]
    event(n,a,KEY,89);assert [v.text for v in a.frame.labels]==["45","2"]
    # New / uses signed truncation, left association, and the same
    # precedence as multiplication. A zero divisor aborts the event.
    src="""APP BOTH
DIM X
DIM Y
ON START
 X=1+12/3*2
 Y=-32768/-1
ENDON
ON KEY
 X=99
 Y=10/(EVENTVALUE()-88)
ENDON
DRAW TEXT
 LABEL 0,0,X
 LABEL 0,1,Y
ENDDRAW
DRAW GUI
 LABEL 0,0,X
 LABEL 0,20,Y
ENDDRAW
"""
    n,a=make(src,TEXT);assert [v.text for v in a.frame.labels]==["9","-32768"]
    event(n,a,KEY,88);assert [v.text for v in a.frame.labels]==["9","-32768"]
    event(n,a,MODE,GUI);event(n,a,KEY,90);assert [v.text for v in a.frame.labels]==["99","5"]
    for expression,want in (("9/-2",-4),("-9/-2",4),("32767/-32768",0),("-32768/-32768",1),("20/3/2",3),("16/(8/2)",4),("2*6/4+1",4),("65535/2",0)):
        src=f"APP TEXT\nDRAW TEXT\nLABEL 0,0,{expression}\nENDDRAW"
        n,a=make(src,TEXT);assert a.frame.labels[0].text==str(want)
    # Array checks prevent neighboring array/string alias even though the
    # address would be in the application's global memory.
    src="""APP GUI
DIM A(2)
DIM B(2)
DIM N
ON START
 A(0)=65
 A(1)=66
 B(0)=67
 B(1)=68
 N=2
ENDON
ON KEY
 IF EVENTVALUE()=88 THEN
   A(-1)=66
 ELSE
   N=3
 ENDIF
ENDON
DRAW GUI
 LABELBUF 0,0,A,N
 LABELBUF 0,1,B,2
ENDDRAW
"""
    n,a=make(src,GUI);assert [v.text for v in a.frame.labels]==["AB","CD"]
    event(n,a,KEY,88);event(n,a,KEY,89);assert [v.text for v in a.frame.labels]==["AB","CD"]
    # 16-bit multiplication and shared decimal formatter: independently
    # compute products and signed decimals at edge and seeded operands.
    rng=random.Random(310)
    pairs=[(0,0),(0,65535),(32768,1),(32767,65535),(65535,65535),(256,256),(32768,32768),(1,65535)]+[(rng.randrange(65536),rng.randrange(65536)) for _ in range(10)]
    for x,y in pairs:
        src=f"APP TEXT\nDRAW TEXT\nLABEL 0,0,{x}*{y}\nLABELU 0,1,{x}*{y}\nENDDRAW"
        n,a=make(src,TEXT);v=x*y&65535
        assert [l.text for l in a.frame.labels]==[str(v if v<32768 else v-65536),str(v)]
    # Sealed frame fault on unlimited loop must preserve prior state.
    src="""APP TEXT
DIM X
ON KEY
  WHILE TRUE
    X=X+1
  WEND
ENDON
DRAW TEXT
 LABEL 0,0,"safe"
ENDDRAW
"""
    raw=compile_app(src,budget=128);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    event(n,a,KEY,65);assert a.frame.labels[0].text=="safe"
    # All user-facing examples are independently compiled/executed.
    n,a=make((ROOT/"Software/sdk/BUFFER.BAS").read_text(),GUI);assert a.frame.view.text=="ABCD"
    event(n,a,KEY,90);assert a.frame.view.text=="AZCD"
    n,a=make((ROOT/"Software/sdk/ARITH.BAS").read_text(),TEXT)
    assert [l.text for l in a.frame.labels]==["-32768","65535","5","-5","1","10"]
    return count,cycles

def main():
    for src in INVALID:
        try:compile_app(src)
        except BasicError:pass
        else:raise AssertionError(src)
    for budget in (0,-1,32768,True):
        try:compile_app(COUNTER,budget=budget)
        except BasicError:pass
        else:raise AssertionError(budget)
    raw=compile_app(COUNTER);p=decode(raw)
    assert p.flags==BOTH and p.text_entry!=p.gui_entry
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/"test.ATX3"
        cmd=[sys.executable,str(ROOT/"Software/sdk/atlas_basic.py"),"--app",str(ROOT/"Software/sdk/COUNTER.BAS"),str(out)]
        subprocess.run(cmd,check=True)
        assert out.read_bytes()==raw
        assert subprocess.run(cmd,capture_output=True).returncode==2
    count,cycles=run_basic_cases(*assembled())
    print(f"PASS BASIC app compiler {len(INVALID)} negative source cases; {count} native Hack events, {cycles} instructions")
if __name__=="__main__":main()

"""Language 0.2 structured branches/loops compile to the existing ATX2 ABI."""
import sys,unittest,random,operator
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic import compile_source as basic
from atlas_python import compile_source as python
from atlas_c import compile_source as c
from atlas_os_api import AtlasProgram
from atlas_program import run,ProgramError

def cw(body):
    return '#include "atlasos.h"\nint main(void) {\n'+body+'\n}'
PY_SRC="""import atlasos
i = 1
total = 0
result = 0
while i <= 5:
    total = total+i
    atlasos.putc(48+i)
    i = i+1
if total == 15:
    result = 42
else:
    result = 0
atlasos.putc(10)
exit(result)
"""
BASIC_SRC="""LET I=1
LET TOTAL=0
LET RESULT=0
WHILE I <= 5
  TOTAL=TOTAL+I
  PUTC 48+I
  I=I+1
WEND
IF TOTAL = 15 THEN
  RESULT=42
ELSE
  RESULT=0
ENDIF
PUTC 10
EXIT RESULT
"""
C_SRC=cw("""int i=1;
int total=0;
int result=0;
while (i<=5) {
  total=total+i;
  atlasos_putc(48+i);
  i=i+1;
}
if (total==15) {
  result=42;
} else {
  result=0;
}
atlasos_putc(10);
return result;""")
def success_cases():
    expected=[(python(PY_SRC),42,b"12345\n"),(basic(BASIC_SRC),42,b"12345\n"),(c(C_SRC),42,b"12345\n")]
    expected += [
      (python("x=0\nif 65535 < 0:\n x=7\nelse:\n x=9\nexit(x)"),7,b""),
      (basic("X=0\nIF 65535 < 0 THEN\n X=7\nELSE\n X=9\nENDIF\nEXIT X"),7,b""),
      (c(cw("int x=0; int a=65535; if(a<0){x=7;} else {x=9;} return x;")),7,b""),
      (c(cw("int x=0; unsigned int a=65535U; if(a<0){x=7;} else {x=9;} return x;")),9,b""),
      (c(cw("int x=0; if(32768U>32767){x=1;} return x;")),1,b""),
      (python("x=0\nif 1 != 2:\n x=x+1\n if 32767 >= 32768:\n  x=x+2\nif 0:\n x=99\nexit(x)"),3,b""),
      (basic("X=0\nIF 1 <> 2 THEN\n X=X+1\n IF 32767 >= 32768 THEN\n  X=X+2\n ENDIF\nENDIF\nIF 0 THEN\n X=99\nENDIF\nEXIT X"),3,b""),
      (c(cw("int x=0; if(1!=2){x=x+1; if(32767>=32768){x=x+2;}} if(0){x=99;} return x;")),3,b""),
      (python("x=5\nwhile x:\n x=x-1\nexit(x)"),0,b""),
      (basic("X=5\nWHILE X\n X=X-1\nWEND\nEXIT X"),0,b""),
      (c(cw("int x=5; while(x){x=x-1;} return x;")),0,b""),
    ]
    return expected

def fault_cases():
    return [python('x=0\nprint("start")\nwhile 1:\n x=x+1\nexit(x)'),
            basic('X=0\nPRINT "start"\nWHILE 1\n X=X+1\nWEND\nEXIT X'),
            c(cw('int x=0; atlasos_putc(65); while(1){x=x+1;} return x;'))]

class ControlFlow(unittest.TestCase):
    def test_results_and_parity(self):
        cases=success_cases()
        self.assertEqual(cases[0][0],cases[1][0]);self.assertEqual(cases[0][0],cases[2][0])
        self.assertEqual(cases[3][0],cases[4][0])
        for raw,value,output in cases:
            r=run(raw,api=True)
            self.assertEqual((r.value,r.output),(value,output))
    def test_comparison_edges(self):
        rng=random.Random(16)
        pairs=[(0,0),(0,65535),(65535,0),(32767,32768),(32768,32767),(65535,65535),(32768,32768)]
        pairs += [(rng.randrange(65536),rng.randrange(65536)) for _ in range(32)]
        ops=[("==","=",operator.eq),("!=","<>",operator.ne),("<","<",operator.lt),("<=","<=",operator.le),(">",">",operator.gt),(">=",">=",operator.ge)]
        signed=lambda x:x if x<32768 else x-65536
        for a,b in pairs:
            for pyop,bop,fn in ops:
                svar=int(fn(signed(a),signed(b)))+1
                uvar=int(fn(a,b))+1
                sources=((python,f"x=0\nif {a}{pyop}{b}:\n x=2\nelse:\n x=1\nexit(x)",svar),
                         (basic,f"X=0\nIF {a}{bop}{b} THEN\n X=2\nELSE\n X=1\nENDIF\nEXIT X",svar),
                         (c,cw(f"int x=0; if({a}{pyop}{b}){{x=2;}}else{{x=1;}}return x;"),svar),
                         (c,cw(f"int x=0; if({a}U{pyop}{b}){{x=2;}}else{{x=1;}}return x;"),uvar))
                for compile_,source,expected in sources:
                    self.assertEqual(run(compile_(source),api=True).value,expected,(source,expected))
    def test_budget(self):
        for raw in fault_cases():
            with self.assertRaises(ProgramError) as e:run(raw,api=True)
            self.assertEqual(e.exception.code,"ATX_BUDGET")
    def test_graphics_loop_parity(self):
        py="import atlasos\nx=10\ni=0\natlasos.gfx_clear(3)\nwhile i<4:\n atlasos.fill_rect(x,20,7,4,224)\n x=x+10\n i=i+1\natlasos.present()\nexit(42)"
        bas="X=10\nI=0\nGFXCLEAR 3\nWHILE I<4\n FILLRECT X,20,7,4,224\n X=X+10\n I=I+1\nWEND\nPRESENT\nEXIT 42"
        cs='#include "atlasos_graphics_draft.h"\nint main(void){int x=10;int i=0;atlasos_gfx_clear(3);while(i<4){atlasos_fill_rect(x,20,7,4,224);x=x+10;i=i+1;}atlasos_present();return 42;}'
        raw=python(py,graphics=True)
        self.assertEqual(raw,basic(bas,graphics=True));self.assertEqual(raw,c(cs,graphics=True))
        r=run(raw,api=True,graphics=True)
        self.assertEqual((r.value,r.graphics),(42,((0,0,854,480,3),)+tuple((x,20,7,4,224) for x in (10,20,30,40))))
    def test_rejects_nested_declarations_exits_and_unbounded_host_syntax(self):
        for compile_,sources in [
            (python,["if 1:\n x=0\nexit(x)","x=0\nwhile x:\n exit(1)","x=0\nwhile x:\n x=x-1\nelse:\n x=1","x=0\nif 1<2<3:\n x=2","x=0\nif x and 1:\n x=2","x=0\nwhile x:\n break"]),
            (basic,["IF 1 THEN\n X=0\nENDIF\nEXIT X","X=0\nWHILE X\n EXIT 1\nWEND","X=0\nIF X THEN\n X=1","X=0\nELSE\nX=1","WHILE 1\nWEND\nWEND","X=0\nIF 1 < 2 < 3 THEN\n X=1\nENDIF"]),
            (c,[cw("if(1){int x=0;} return 0;"),cw("if(1){return 1;} return 0;"),cw("int x=0; while(x) x=x-1; return x;"),cw("int x=0; if(x&&1){x=1;} return x;"),cw("while(1){break;} return 0;")])]:
            for source in sources:
                with self.subTest(source=source),self.assertRaises(ValueError):compile_(source)
    def test_branch_fixup_safety(self):
        p=AtlasProgram();p.push(1);pending=p.jump_if_zero();p.push(42);p.halt()
        with self.assertRaises(ValueError):p.to_bytes()
        p.patch(pending,2);self.assertEqual(run(p.to_bytes(),api=True).value,42)
        with self.assertRaises(ValueError):p.patch(pending,0)
        q=AtlasProgram();q.jump(99);q.push(0);q.halt()
        with self.assertRaises(ValueError):q.to_bytes()
if __name__=="__main__":unittest.main()

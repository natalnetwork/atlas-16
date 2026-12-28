"""First restricted Jack-to-ATX2 front end, separate from full VM compiler."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_jack import compile_source as jack
from atlas_basic import compile_source as basic
from atlas_program import run,ProgramError
JOY="""class Main {
 function int main() {
   var int result;
   do AtlasOS.printText("HELLO ATLAS16");
   let result = 41 + AtlasOS.version();
   return result;
 }
}"""
LOOP="""class Main {
 function int main() {
   var int i, total, result;
   let i = 1;
   let total = 0;
   let result = 0;
   while (i < 6) {
     let total = total + i;
     do AtlasOS.putChar(48 + i);
     let i = i + 1;
   }
   if (total = 15) { let result = 42; } else { let result = 0; }
   do AtlasOS.putChar(10);
   return result;
 }
}"""
NUMBER="""class Main { function int main() {
 var int x;
 let x = -32767 - 1;
 do AtlasOS.printInt(x);
 do AtlasOS.printWord(x);
 return 42;
} }"""
GFX="""class Main { function int main() {
 var int x, i;
 let x = 10;
 let i = 0;
 do AtlasOS.gfxClear(3);
 while (i < 4) {
    do AtlasOS.fillRect(x,20,7,4,224);
    let x = x+10;
    let i = i+1;
 }
 do AtlasOS.present();
 return 42;
} }"""
def wrap(body):return "class Main { function int main() {"+body+"} }"
def success_cases():
    return [(jack(JOY),42,b"HELLO ATLAS16\n"),(jack(LOOP),42,b"12345\n"),(jack(NUMBER),42,b"-32768\n32768\n"),
            (jack(wrap("var int x; let x = ~0; if(x < 0){let x=42;} return x;")),42,b""),
            (jack(wrap("return 2 + 3 - 4;")),1,b""),
            (jack(wrap("return true & ~false;")),65535,b"")]
def fault_cases():
    return [jack(wrap('var int x; do AtlasOS.putChar(65); while(true){let x=x+1;} return x;'))]
class JackSDK(unittest.TestCase):
    def test_examples(self):
        cases=success_cases()
        self.assertEqual(cases[0][0],basic((ROOT/'Software/sdk/HELLO.BAS').read_text()))
        self.assertEqual(cases[2][0],basic((ROOT/'Software/sdk/NUMDEMO.BAS').read_text().replace('32768','-32767-1',1)))
        for raw,value,output in cases:
            r=run(raw,api=True);self.assertEqual((r.value,r.output),(value,output))
        raw=jack(GFX,graphics=True)
        self.assertEqual(raw,basic((ROOT/'Software/sdk/BARDEMO.BAS').read_text(),graphics=True))
        self.assertEqual(run(raw,api=True,graphics=True).value,42)
        with self.assertRaises(ValueError):jack(GFX)
    def test_reject(self):
        cases=["class Main { function void main() { return; }}",
               "class Main { function int main(int x) { return x; }}",
               "class Main { function int main() {return 0;} function int f() {return 1;} }"]
        cases += [wrap(s) for s in ("return 32768;","return 2 * 3;","return missing;","let x = 1;return 0;",
                "do Host.exec(\"anything\");return 0;","do AtlasOS.putChar();return 0;",
                "var int x,x; return 0;","if(true){return 0;}return 1;",
                "return null;","return 0; let x=1;","var int x;let x[0]=1;return x;",
                "do AtlasOS.gfxClear(1);return 0;","return 1 <= 2;")]
        for source in cases:
            with self.subTest(source=source),self.assertRaises(ValueError):jack(source)
    def test_budget(self):
        for raw in fault_cases():
            with self.assertRaises(ProgramError) as e:run(raw,api=True)
            self.assertEqual(e.exception.code,"ATX_BUDGET")
if __name__=="__main__":unittest.main()

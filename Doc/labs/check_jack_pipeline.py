#!/usr/bin/env python3
"""One complete offline Jack -> VM -> Hack -> CPU trace, not a VM conformance suite."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Software/tools"), str(ROOT/"Tools")]
from hack_ref import Hack
from hackasm import first_pass, second_pass

EXPECTED_VM = """function Sys.init 0
push constant 21
push constant 21
add
pop static 0
push constant 0
return
"""
def check(temp):
    src = ROOT/"Software/atlas16/src/main/java"
    target = temp/"classes"
    jack = temp/"Sys.jack"
    shutil.copyfile(ROOT/"Doc/labs/Sys.jack", jack)
    # Inspect the real tokenizer through its public API.
    trace = temp/"TokenTrace.java"
    trace.write_text("""import java.nio.file.Path;
import br.com.natalnetwork.atlas16.jack.JackTokenizer;
class TokenTrace {
    public static void main(String[] args) throws Exception {
        JackTokenizer t = new JackTokenizer(Path.of(args[0]));
        while (t.hasMoreTokens()) {
            t.advance();
            System.out.println(t.tokenType() + ":" + t.identifier());
        }
    }
}
""")
    compiler = (["javac","--release","17"] if shutil.which("javac") else
                ["java","-m","jdk.compiler/com.sun.tools.javac.Main","-source","17","-target","17"])
    subprocess.run(compiler+["-d",str(target),*map(str,sorted(src.rglob("*.java"))),str(trace)],check=True)
    tokens = subprocess.check_output(["java","-cp",str(target),"TokenTrace",str(jack)],text=True).splitlines()
    expected = """KEYWORD:class IDENTIFIER:Sys SYMBOL:{ KEYWORD:static KEYWORD:int IDENTIFIER:result SYMBOL:;
KEYWORD:function KEYWORD:void IDENTIFIER:init SYMBOL:( SYMBOL:) SYMBOL:{
KEYWORD:let IDENTIFIER:result SYMBOL:= INT_CONST:21 SYMBOL:+ INT_CONST:21 SYMBOL:;
KEYWORD:return SYMBOL:; SYMBOL:} SYMBOL:}""".split()
    assert tokens == expected, tokens
    subprocess.run(["java","-cp",str(target),"br.com.natalnetwork.atlas16.Main","jack",str(jack)],check=True)
    assert jack.with_suffix(".vm").read_text() == EXPECTED_VM
    subprocess.run([sys.executable,str(ROOT/"Software/tools/vm2asm.py"),str(jack.with_suffix(".vm"))],check=True)
    asm = jack.with_suffix(".asm")
    subprocess.run([sys.executable,str(ROOT/"Software/tools/hackasm.py"),str(asm)],check=True)
    lines = asm.read_text().splitlines()
    symbols = first_pass(lines)
    words = [int(x,2) for x in second_pass(lines,symbols)]
    assert words == [int(x,2) for x in jack.with_suffix(".hack").read_text().splitlines()]
    assert len(words)==134
    assert (symbols["Sys.init"], symbols["Sys.init$ret.1"], symbols["Sys.0"]) == (51,51,16)
    assert words[51:58] == [0x0015,0xec10,0x0000,0xfc20,0xe308,0x0000,0xfdc8]
    assert words[65:70] == [0x0000,0xfca8,0xfc10,0xeca0,0xf088]
    # Sys.init and return label coincide: deliberately stop on first genuine
    # return, not on initial entry, and do not claim a bootable system.
    for saved in ((0,0,0,0),(111,222,333,444)):
        cpu=Hack()
        cpu.ram[1:5]=saved
        for n in range(1,133):
            cpu.step(words[cpu.pc])
            if n==51:
                assert cpu.pc==51 and cpu.ram[:5]==[261,261,256,saved[2],saved[3]]
                assert cpu.ram[256:261]==[51,*saved]
            elif n==65:
                assert cpu.ram[0]==263 and cpu.ram[261:263]==[21,21]
            elif n==70:
                assert cpu.ram[0]==262 and cpu.ram[261]==42
            elif n==75:
                assert cpu.ram[0]==261 and cpu.ram[16]==42
        assert cpu.pc==51 and cpu.ram[0]==257 and cpu.ram[16]==42 and cpu.ram[256]==0
        assert cpu.ram[1:5]==list(saved)
    print(f"PASS {len(tokens)} lexical tokens, 7 VM lines, 134 machine words, 2 x 132 retired CPU instructions, exact stack/frame/result")

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        check(Path(t))

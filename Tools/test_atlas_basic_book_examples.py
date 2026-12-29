#!/usr/bin/env python3
"""Run the beginner lessons on actual assembled Hack and native ATX3."""
import json,subprocess,sys
from pathlib import Path
from test_atlas_native_basic_for import assembled as native_assembled
from test_atlas_native_basic_concat import ConcatCPU
from test_atx3_native_event import Native,assembled as app_assembled,STATUS
from atlas_app import AppMachine,AppError,TEXT,GUI,START,KEY,ACTION,MODE
ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/"Doc/basic_examples"
WORKSHOPS=ROOT/"Doc/basic_workshops"
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic_app import compile_app

def native_cases():
    rom,l=native_assembled(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True,string_input=True,basic_val=True,basic_str=True,basic_concat=True,basic_chr=True)
    cases=[
      ("01-HELLO.BAS",["Hello World"],0,[]),
      ("02-ZAHLEN.BAS",["10","21","2","1"],0,[]),
      ("03-TEST.BAS",["Gross"],0,[]),
      ("04-SUMME.BAS",["15"],15,[]),
      ("05-ZAEHLER.BAS",["3","2","1"],0,[]),
      ("06-LISTE.BAS",["21"],21,[]),
      ("07-TEXT.BAS",["Hallo Atlas","11","65"],0,[]),
      ("08-EINGABE.BAS",["42"],42,[20,22]),
      ("09-GRENZE.BAS",["-32768","-2","-1"],0,[]),
      ("10-FEHLER.BAS",[],0,[]),
      ("PREIS.BAS",["48"],0,[]),
      ("LAENGE.BAS",["5"],0,[]),
    ]
    steps=0
    def signed(word):return word if word<32768 else word-65536
    for name,expected,ret,inputs in cases:
        raw=(BOOK/name if (BOOK/name).exists() else WORKSHOPS/name).read_text().strip()
        m=ConcatCPU();words=list(map(ord,raw))
        m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=2048
        def call(pc):
            nonlocal steps
            m.pc=pc
            for n in range(1500000):
                m.step(rom[m.pc])
                if m.pc==l["RETURN"]:break
            else:raise AssertionError((name,"timeout"))
            steps+=n+1
            return m.ram[4482:4486]
        result=call(0)
        for val in inputs:
            assert result[0]==12,(name,result)
            m.ram[5849]=val&65535
            result=call(l["BASIC_CONTROL_RESUME"])
        if name=="10-FEHLER.BAS":assert result==[8,0,0,2],(name,result)
        else:
            assert result==[1,ret&65535,len(expected),0],(name,result)
            output=[]
            for ptr,tag in zip(m.ram[4512:4512+len(expected)],m.ram[4800:4800+len(expected)]):
                output.append(''.join(map(chr,m.ram[ptr:ptr+tag-1])).replace('""','"') if tag else str(signed(ptr)))
            assert output==expected,(name,output,expected)
        assert m.ram[256:256+len(words)]==words,name
        print("PASS lesson",name,result,expected)
    return len(cases),steps

def app_cases():
    rom,labels=app_assembled()
    files=sorted(BOOK.glob("1[1-5]-*.BAS"))+[WORKSHOPS/"TEILE.BAS"];sources=[p.read_text() for p in files]
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(s=>Buffer.from(c.compile(s)).toString("hex"))));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    count=cycles=0
    for p,source,bytehex in zip(files,sources,got):
        raw=compile_app(source);assert raw.hex()==bytehex,p
        a=AppMachine(raw,TEXT);n=Native(rom,labels,raw)
        def event(kind,mode,value,oracle=a,status=1):
            nonlocal count,cycles
            count+=1;cycles+=n.event(kind,mode,value,status,oracle)
        def labels_are(*values):assert [x.text for x in a.frame.labels]==list(values),(p,a.frame.labels,values)
        event(START,TEXT,0)
        if p.name.startswith("11"):
            labels_are("Hallo Atlas","42")
        elif p.name.startswith("12"):
            labels_are("Plus druecken","0");a.key(43);event(KEY,TEXT,43);labels_are("Plus druecken","1")
            a.switch(GUI);event(MODE,GUI,0);labels_are("1");a.action(1);event(ACTION,GUI,1);labels_are("2")
            a.switch(TEXT);event(MODE,TEXT,0);labels_are("Plus druecken","2")
        elif p.name=="TEILE.BAS":
            labels_are("Fertige Teile (+)","0");a.key(43);event(KEY,TEXT,43);labels_are("Fertige Teile (+)","1")
            a.switch(GUI);event(MODE,GUI,0);labels_are("Fertige Teile","1")
            a.action(7);event(ACTION,GUI,7);labels_are("Fertige Teile","2")
            a.switch(TEXT);event(MODE,TEXT,0);labels_are("Fertige Teile (+)","2")
        elif p.name.startswith("13"):
            labels_are("0","0","1");a.key(65);event(KEY,TEXT,65);labels_are("1","65","1")
            a.switch(GUI);event(MODE,GUI,0);labels_are("3","0","2")
        elif p.name.startswith("14"):
            labels_are("ABC","65535");assert a.frame.view.text=="Atlas" and a.frame.view.caret==2
            a.switch(GUI);event(MODE,GUI,0);labels_are("ABC","65535");assert a.frame.view.text=="Atlas"
        else:
            labels_are("1");before=(a.memory,a.frame)
            try:a.key(65)
            except AppError as e:assert STATUS[e.code]==6,(e.code,STATUS[e.code])
            else:raise AssertionError("fault expected")
            assert (a.memory,a.frame)==before;event(KEY,TEXT,65,None,6);labels_are("1")
        print("PASS lesson",p.name,"Python/browser compiler parity and native events")
    return len(files),count,cycles

if __name__=="__main__":
    text=(BOOK.parent/"AtlasBASIC-Handbuch.md").read_text()
    for path in [*BOOK.glob("*.BAS"),*WORKSHOPS.glob("*.BAS")]:
        assert f"```basic\n{path.read_text().rstrip()}\n```" in text,("printed example differs",path)
    n,steps=native_cases();a,events,cycles=app_cases()
    from atlas_basic import compile_source
    from atlas_program import run
    r=run(compile_source((BOOK/"16-OSINFO.BAS").read_text()),api=True)
    assert (r.value,r.output)==(0,b"1\n256\n1\n")
    print("PASS legacy ATX2 OS queries (reference model, not native console)")
    print(f"PASS book lessons: {n} native programs {steps} Hack instructions; {a} APPs, {events} native events {cycles} instructions")

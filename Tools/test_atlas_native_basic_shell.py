"""Linked native BASIC file command, actual Hack ROM and console.

Independent mailbox fixture drives filesystem status; checksum parser
also exercised with real packed volume sectors, no board I/O.
"""
import argparse,tempfile,struct
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atx3_text_shell import TextShell
from atlasfs import build_image,parse_image
from test_atlas_program import image as atx1_image
from test_atlas_basic_app import COUNTER,compile_app
ROOT=Path(__file__).resolve().parents[1]

def main():
    a=argparse.ArgumentParser();a.add_argument("--legacy-red",action="store_true");a.add_argument("--union",action="store_true");args=a.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);kw=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,sound_test=True,monitor_import=True,app_text=True)
        if not args.legacy_red:kw["native_basic"]=True
        if args.union:kw["app_gui"]=True
        meta=build_boot(p,**kw)
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        count=cycles=0
        def advance(m,start,limit=12000000):
            nonlocal cycles
            m.pc=labels[start]
            for i in range(limit):
                m.step(rom[m.pc])
                if m.pc in (labels["KEY_POLL"],labels["CONSOLE_STEP"],labels["FILE_SUBMIT"]):
                    cycles+=i+1;return
            raise AssertionError((start,m.pc))
        def ready(m):
            m.ready=True;m.ram[155]=1;m.ram[187]=0;m.ram[189]=1;m.ram[44]=8
            m.ram[157]=0;m.ram[158]=0;m.ram[146]=0;m.ram[147]=2
            # Native console present but text shadow seeded by fixture.
            m.ram[13604]=0;m.ram[13605]=0;m.ram[13606]=10000;m.ram[13619]=0
        def command(m,text):
            m.ram[157]=len(text);m.ram[160:160+len(text)]=list(map(ord,text));m.ram[158]=0
            advance(m,"SHELL_DISPATCH")
        def stage(m,raw):
            m.ram[131]=len(raw);m.ram[4096:6144]=struct.unpack("<2048H",raw.ljust(4096,b"\0"))
            m.ram[43]=0;m.ram[44]=12;m.ram[155]=6
            advance(m,"SHELL_TYPE_READ")
        def stream(m,outcome,initial=0):
            for _ in range(1200):
                m.ready=True;advance(m,"CONSOLE_STEP")
                if m.ram[155]==1 and m.ram[187]>initial and not m.ram[146] and m.ram[13619]==0:break
            else:raise AssertionError(("BASIC shell response timeout",m.ram[155],m.ram[188]))
            assert m.ram[188]==outcome,(m.ram[188],outcome)
            assert m.front==m.ram[10000:13604]
            return ["".join(chr(w&255) for w in m.front[i*106:(i+1)*106]) for i in range(34)]
        def request(m):
            ready(m);command(m,"bAsIc p.bas")
            assert m.ram[43]==3 and m.ram[155]==5,("BASIC command absent or did not request lookup",m.ram[43],m.ram[155],m.ram[188])
            assert struct.pack("<8H",*m.ram[94:102])==b"P.BAS"+b"\x00"*11
            m.ram[43]=0;m.ram[44]=9;advance(m,"SHELL_STEP")
            assert m.ram[43]==4 and m.ram[155]==6
        def transcript(rows,expect):
            assert [r[:len(e)] for r,e in zip(rows[1:],expect)]==expect,(rows[:len(expect)+1],expect)
        for raw,expect,st,outcome in (
            (b"A=0\nWHILE A<3\nPRINT A\nA=A+1\nWEND\nEXIT 42",["0","1","2","BASIC OK 42","ATLAS> "],1,73),
            (b"print -32768\r\nprint 65535\r\nprint 32767\r\nprint 10000\r\nprint 100\r\nEXIT -1",["-32768","-1","32767","10000","100","BASIC OK -1","ATLAS> "],1,73),
            (b"PRINT 7\nLET A=Z",["BASIC ERROR 4 LINE 2","ATLAS> "],4,74),
            (b"PRINT 7\nIF 1 THEN",["BASIC ERROR 2 LINE 2","ATLAS> "],2,74),
            (b"WHILE 1\nWEND",["BASIC ERROR 7 LINE 1","ATLAS> "],7,74),
            (b"PRINT 1\x00",["BASIC ERROR 2 LINE 1","ATLAS> "],2,74),
            (b"\n"*200+b"PRINT 7",["7","BASIC OK 0","ATLAS> "],1,73),
            (b"\n"*200+b"PRINT Z",["BASIC ERROR 4 LINE 201","ATLAS> "],4,74),
            (b"",["BASIC OK 0","ATLAS> "],1,73)):
            m=TextShell();request(m);old=m.ram[10000:13604]
            # MOUNT has already validated and cached the directory names.
            # BASIC must never overwrite that cache or the MORE cursor.
            cache=[(i*137+0x5a5a)&65535 for i in range(2304)]
            m.ram[6912:9216]=cache;m.ram[245]=256;m.ram[246]=112
            for a,v in zip((3000,3001,3034,3035),(1,1,13,16)):m.ram[a]=v
            stage(m,raw)
            assert m.ram[6912:9216]==cache and m.ram[245:247]==[256,112],"BASIC clobbered mounted directory snapshot"
            assert [m.ram[a] for a in (3000,3001,3034,3035)]==[1,1,13,16],"BASIC clobbered loaded font metadata"
            assert m.ram[9990]==st and m.ram[189]==1
            if st!=1:assert m.ram[9991:9993]==[0,0]
            assert m.ram[10000:13604]==old,"interpreter clobbered console shadow"
            rows=stream(m,outcome);transcript(rows,expect);assert m.bank==0x4567
            count+=1
        for status,outcome in ((0x8004,75),(0x8001,75),(0x8002,75),(0,75)):
            m=TextShell();ready(m);m.display=status;command(m,"BASIC P.BAS");assert m.ram[43]==0
            stream(m,outcome);count+=1
        m=TextShell();ready(m);m.ram[189]=0;command(m,"BASIC P.BAS");stream(m,10);count+=1
        m=TextShell();request(m);stage(m,b" "*2049);stream(m,12);assert m.ram[9990:9993]==[0,0,0];count+=1
        # The real AtlasFS file checksum parser, not a bypass, must gate
        # execution.  Test odd-sized data and a corrupted sector.
        for corrupt in (False,True):
            m=TextShell();ready(m);raw=b"PRINT 72\nEXIT 9";volume=build_image({"P.BAS":raw});entry=parse_image(volume).entries[0]
            command(m,"BASIC P.BAS")
            hdr=struct.unpack_from("<256H",volume)
            m.ram[44]=9;m.ram[43]=4;m.ram[31]=2;m.ram[155]=6
            m.ram[45:50]=[hdr[4],hdr[6],hdr[7],hdr[8],hdr[9]]
            m.ram[110:115]=[entry.first_lba,entry.sectors,entry.size_bytes&65535,entry.size_bytes>>16,entry.checksum]
            advance(m,"FS_STEP");assert m.ram[44]==11
            for index in range(entry.sectors):
                data=bytearray(volume[(entry.first_lba+index)*512:(entry.first_lba+index+1)*512])
                if corrupt and index==0:data[1]^=1
                m.ram[3840:4096]=struct.unpack("<256H",data);advance(m,"FILE_PARSE")
                if m.ram[44]!=11:break
            assert m.ram[44]==(4 if corrupt else 12),m.ram[44]
            advance(m,"SHELL_TYPE_READ")
            rows=stream(m,13 if corrupt else 73)
            if not corrupt:transcript(rows,["72","BASIC OK 9","ATLAS> "])
            else:assert m.ram[9990:9993]==[0,0,0]
            count+=1
        # Existing RUN legacy and native TEXT app still work after BASIC
        # reused the ATX local workspace; separate setup per successful run.
        m=TextShell();request(m);stage(m,b"PRINT 5");stream(m,73)
        ready(m);command(m,"RUN A.ATX");m.ram[43]=0;m.ram[44]=9;advance(m,"SHELL_STEP")
        stage(m,atx1_image([(1,42),(0,0)]));stream(m,19);assert m.ram[9218]==42
        ready(m);command(m,"RUN C.ATX");m.ram[43]=0;m.ram[44]=9;advance(m,"SHELL_STEP")
        stage(m,compile_app(COUNTER));assert m.ram[155]==13 and m.ram[2805]==1
        count+=2
        print(f"PASS linked native BASIC shell {count} cases, {cycles} Hack instructions, {meta['rom_words']} ROM words")
if __name__=="__main__":main()

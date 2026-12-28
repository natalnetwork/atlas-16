"""Linked shell candidate: verified staging entry, actual native app and shell exit."""
from pathlib import Path
import tempfile,struct
from hack_ref import Hack
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from atlas_app import AppMachine,TEXT
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from test_atx3_text_render import expected
from test_atx3_banked import frame_ddr,FRAME_BANKS,STATE_BANKS
from atlasfs import build_image,parse_image
from test_atlas_program import image as atx1_image

class TextShell(Hack):
    def __init__(self):
        super().__init__();self.ram[:]=[0]*16384;self.bank=0x4567;self.banks={b:[0xdead]*4096 for b in range(208,213)}
        self.display=0x8000;self.ready=True;self.staging=False;self.stage=[];self.front=[0x1234]*3604;self.commits=0;self.selects=[]
        self.ram[20]=2;self.ram[44]=12;self.ram[142]=2;self.ram[147]=2
        self.ram[155]=6;self.ram[9664]=1;self.ram[13604]=14;self.ram[13605]=12;self.ram[13606]=10000+12*106+14;self.ram[13607]=0x1e00
        self.ram[10000:13604]=[0x1e00+(i%95+32) for i in range(3604)]
        self.shell_shadow=self.ram[10000:13604];self.ram[13619]=1
    def read(self,a):
        a &= 32767
        if a==0x6430:return self.bank
        if 28672<=a<32768:
            b=self.bank&0x3fff;assert b in self.banks
            if b in (208+self.ram[2806],210+self.ram[2806]):assert self.bank&0x4000
            return self.banks[b][a-28672]
        if a==24709:return self.display
        if a==24705:return 2 if self.staging else int(self.ready)
        if a==24707:return len(self.stage)
        return super().read(a)
    def write(self,a,v):
        a &= 32767;v &=65535
        if a==0x6430:
            assert v==0x4567 or (v&0x3fff) in self.banks;self.bank=v;self.selects.append(v);return
        if 28672<=a<32768:
            b=self.bank&0x3fff;assert not self.bank&0x4000
            assert b in (208+1-self.ram[2806],210+1-self.ram[2806],212)
            assert a-28672<(3604 if b==212 else 4096)
            self.banks[b][a-28672]=v;return
        if a==24704:
            if v==1:assert self.ready;self.stage=[];self.staging=True
            elif v==2:assert self.staging and len(self.stage)==3604;self.front=self.stage[:];self.staging=False;self.commits+=1;self.ready=False
            elif v==3:self.staging=False
            else:raise AssertionError(v)
            return
        if a==24706:assert self.staging and len(self.stage)<3604;self.stage.append(v);return
        super().write(a,v)

def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);build_boot(p,app_text=True,shell_compact=True)
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        def advance(m,start):
            m.pc=labels[start]
            for i in range(3000000):
                m.step(rom[m.pc])
                if m.pc in (labels["KEY_POLL"],labels["CONSOLE_STEP"],labels["SHELL_START_OUTPUT"],labels["FILE_SUBMIT"]):return i+1
            raise AssertionError((start,m.pc))
        def stage(m,image):
            m.ram[131]=len(image);m.ram[4096:6144]=struct.unpack("<2048H",image.ljust(4096,b"\0"))
        def poll(m):return advance(m,"SHELL_STEP")
        count=cycles=0
        for image,keys in ((editor_image(),[(65,65),(128,10),(66,66),(130,256),(131,261),(139,260)]),(compile_app(COUNTER),[(43,43),(45,45)])):
            m=TextShell();a=AppMachine(image,TEXT);stage(m,image);cycles+=advance(m,"SHELL_TYPE_READ")
            assert m.ram[155]==13 and m.banks[212][:3604]==m.shell_shadow
            assert m.ram[2805]==TEXT and frame_ddr(m,m.ram[2806])==a.frame
            m.ready=False;cycles+=poll(m);assert m.ram[155]==13 and m.commits==0
            m.ready=True;cycles+=poll(m);assert m.ram[155]==14 and m.front==expected(a.frame);count+=1
            for key,translated in keys:
                m.ram[24]+=1;m.ram[25]=key;cycles+=poll(m);a.key(translated)
                assert m.ram[155]==13 and frame_ddr(m,m.ram[2806])==a.frame
                m.ready=True;cycles+=poll(m);assert m.front==expected(a.frame) and m.ram[155]==14
                assert m.banks[212][:3604]==m.shell_shadow;count+=1
            m.ram[24]+=1;m.ram[25]=140;cycles+=poll(m)
            assert m.ram[10000:13604]==m.shell_shadow and m.ram[188]==69 and m.bank==0x4567
            assert m.ram[13604:13606]==[14,12]
            # Complete the ordinary native console response and publish the
            # restored shell transcript, not the previous app shadow.
            advance(m,"SHELL_START_OUTPUT");m.ready=True
            for _ in range(120):
                advance(m,"CONSOLE_STEP")
                if m.ram[155]==1 and m.ram[187]==1 and not m.ram[146] and m.ram[13619]==0:break
            else:raise AssertionError("restored console did not publish")
            assert bytes(v&255 for v in m.front[13*106:13*106+10])==b"APP CLOSED", (m.ram[13604:13606], m.ram[192:215], bytes(v&255 for v in m.front[12*106:15*106]))
            assert bytes(v&255 for v in m.front[14*106:14*106+7])==b"ATLAS> "
            count+=1
        for image,display in ((editor_image(2),0x8000),(editor_image()[:-1],0x8000),(editor_image(),0x8004)):
            m=TextShell();m.display=display;stage(m,image);cycles+=advance(m,"SHELL_TYPE_READ")
            assert m.ram[188]==68 and m.ram[10000:13604]==m.shell_shadow and m.commits==0
            assert m.banks[212]==[0xdead]*4096 and m.bank==0x4567;count+=1
        # Actual native checksum-verified sector parser drives the shell.
        for corrupt in (False,True):
            m=TextShell();raw=editor_image();volume=build_image({"EDIT.ATX":raw});entry=parse_image(volume).entries[0]
            hdr=struct.unpack_from("<256H",volume)
            m.ram[44]=9;m.ram[43]=4;m.ram[31]=2;m.ram[189]=1
            m.ram[45:50]=[hdr[4],hdr[6],hdr[7],hdr[8],hdr[9]]
            m.ram[110:115]=[entry.first_lba,entry.sectors,entry.size_bytes&65535,entry.size_bytes>>16,entry.checksum]
            advance(m,"FS_STEP")
            assert m.ram[44]==11
            for index in range(entry.sectors):
                data=bytearray(volume[(entry.first_lba+index)*512:(entry.first_lba+index+1)*512])
                if corrupt and index==0:data[10]^=1
                m.ram[3840:4096]=struct.unpack("<256H",data)
                advance(m,"FILE_PARSE")
                if m.ram[44]!=11:break
            assert m.ram[44]==(4 if corrupt else 12),m.ram[44]
            cycles+=advance(m,"SHELL_TYPE_READ")
            if corrupt:assert m.ram[188]==13 and m.commits==0 and m.banks[212]==[0xdead]*4096
            else:assert m.ram[155]==13 and frame_ddr(m,m.ram[2806])==AppMachine(raw,TEXT).frame
            count+=1
        # The same opt-in linked ROM must retain original ATX1 dispatch.
        m=TextShell();legacy=atx1_image([(1,42),(0,0)]);stage(m,legacy)
        cycles+=advance(m,"SHELL_TYPE_READ");assert m.ram[9217]==1 and m.ram[9218]==42 and m.ram[188]==19
        count+=1
        print(f"PASS linked native TEXT shell {count} cases, {cycles} Hack instructions, {len(rom)} words")
if __name__=="__main__":main()

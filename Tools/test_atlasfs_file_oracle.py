#!/usr/bin/env python3
"""Independent Hack oracle for validated file reader: no real I/O."""
from pathlib import Path
import tempfile,struct,random
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlasfs import build_image, parse_image

def run_until_yield(machine, rom, symbols, start):
    machine.pc=symbols[start]
    for _ in range(200000):
        machine.step(rom[machine.pc])
        if machine.pc in (symbols["KEY_POLL"],symbols.get("FILE_SUBMIT",-1)):
            return
    raise AssertionError("file parser instruction budget")

def test_entry(words,symbols,image,e,expected,mutate=None,metadata_edit=None):
    m=Hack()
    h=struct.unpack_from("<256H",image)
    m.ram[44]=9;m.ram[43]=4;m.ram[20]=2;m.ram[31]=2
    m.ram[45:50]=[h[4],h[6],h[7],h[8],h[9]]
    m.ram[110:115]=[e.first_lba,e.sectors,e.size_bytes&0xffff,e.size_bytes>>16,e.checksum]
    m.ram[4095]=0xcafe;m.ram[6144]=0xbeef;m.ram[4096:6144]=[0xdead]*2048
    if metadata_edit:metadata_edit(m.ram)
    run_until_yield(m,words,symbols,"FS_STEP")
    if m.ram[44]==11:
        for index in range(e.sectors):
            assert m.ram[132]==e.first_lba+index
            data=bytearray(image[(e.first_lba+index)*512:(e.first_lba+index+1)*512])
            if mutate:mutate(index,data)
            m.ram[3840:4096]=struct.unpack("<256H",data)
            # Guard sentinel 4095 belongs to input buffer and is overwritten;
            # verify output right boundary and staging exactness instead.
            run_until_yield(m,words,symbols,"FILE_PARSE")
            assert m.ram[3840:4096]==list(struct.unpack("<256H",data)),"reader changed source buffer"
            if m.ram[44]!=11:break
            assert m.ram[131]==0,"partial file size published"
    assert m.ram[44]==expected,f"{e.name} size {e.size_bytes}: status {m.ram[44]} expected {expected}"
    assert m.ram[6144]==0xbeef
    if expected==12:
        assert m.ram[131]==e.size_bytes
        if e.sectors:
            actual=struct.pack(f"<{e.sectors*256}H",*m.ram[4096:4096+e.sectors*256])
            assert actual[:e.size_bytes]==e.data
            assert not any(actual[e.size_bytes:])
        else:
            assert m.ram[4096:6144]==[0xdead]*2048
    else:
        assert m.ram[131]==0
        if expected in (3,4,5,6):assert m.ram[110:115]==[0]*5

def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,file_read=True)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        symbols=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        rng=random.Random(2468)
        files={f"F{i:02}":rng.randbytes(n) for i,n in enumerate([0,1,2,3,511,512,513,1023,1024,1025,2047,2048,2049,4095,4096,4097,65536])}
        image=build_image(files)
        volume=parse_image(image)
        count=0
        for e in volume.entries:
            test_entry(words,symbols,image,e,12 if e.size_bytes<=4096 else 13);count+=1
        table={e.size_bytes:e for e in volume.entries}
        # Odd high-byte padding, whole padding word, last-byte corruption.
        for size,index,offset in ((1,0,1),(3,0,3),(511,0,511),(513,1,2),(4095,7,511),(4096,7,0),(512,0,0)):
            def damage(i,data):
                if i==index:data[offset]^=1
            test_entry(words,symbols,image,table[size],4,damage);count+=1
        for edit in (lambda r:r.__setitem__(110,0),lambda r:r.__setitem__(110,32768),
                     lambda r:r.__setitem__(111,0),lambda r:r.__setitem__(111,9),
                     lambda r:r.__setitem__(114,r[114]^1)):
            test_entry(words,symbols,image,table[513],4,metadata_edit=edit);count+=1
        for edit in (lambda r:r.__setitem__(110,1),lambda r:r.__setitem__(111,1),lambda r:r.__setitem__(114,1)):
            test_entry(words,symbols,image,table[0],4,metadata_edit=edit);count+=1
        # While an owned file sector is pending, new commands are dropped.
        for command in (1,2,3,4):
            m=Hack();m.ram[44]=11;m.ram[43]=command;m.ram[31]=1
            run_until_yield(m,words,symbols,"FS_STEP")
            assert m.ram[44]==11 and m.ram[31]==1 and m.ram[43]==0
            count+=1
        for state in (12,13):
            m=Hack();m.ram[44]=state;m.ram[43]=3;m.ram[20]=2;m.ram[31]=2
            m.ram[93]=1;m.ram[94]=65;m.ram[131]=3
            m.ram[45:50]=[4,1,1,2,0]
            run_until_yield(m,words,symbols,"FS_STEP")
            assert m.ram[44]==7 and m.ram[131]==0 and m.ram[27]==1
            count+=1
        # Regression for a caller posting between scheduler instructions:
        # no command was present at the single snapshot, so the new
        # command must wait until the next complete dispatcher pass.
        for profile,state,cmd in (("directory",2,2),("lookup",8,3),("file_read",13,3)):
            out=Path(td)/profile;build_boot(out,**{profile:True})
            rom=[int(line,16) for line in (out/"atlas_boot.hex").read_text().splitlines()]
            syms=first_pass((out/"atlas_boot.asm").read_text().splitlines())
            m=Hack();m.ram[44]=state;m.ram[20]=2;m.ram[31]=2
            m.ram[45:50]=[4,1,1,2,0];m.ram[93]=1;m.ram[94]=65
            m.pc=syms["FS_STEP"];posted=False
            for _ in range(1000):
                instruction=rom[m.pc]
                if not posted and instruction==0xfc10 and m.a==43:
                    m.step(instruction);m.ram[43]=cmd;posted=True
                else:m.step(instruction)
                if m.pc==syms["KEY_POLL"]:break
            else:raise AssertionError("late command dispatcher did not yield")
            assert posted and m.ram[44]==state and m.ram[43]==cmd,profile
            run_until_yield(m,rom,syms,"FS_STEP")
            assert m.ram[44]==7 and m.ram[43]==0 and m.ram[27]==1,profile
            count+=1
        print(f"PASS {count} bounded file-read and atomic dispatch oracle fixtures")
if __name__=="__main__":main()

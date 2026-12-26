"""Canonical/corrupted AtlasFS directories for actual guest CPU tests."""
import struct
from atlasfs import build_image, sum16

def put_word(data, index, value):
    struct.pack_into("<H", data, index*2, value)

def header_checksum(data):
    put_word(data,10,0)
    put_word(data,10,(-sum16(data[:512]))&0xffff)

def directory_checksum(data):
    data_start=struct.unpack_from("<H",data,16)[0]
    put_word(data,9,sum16(data[512:data_start*512]))
    header_checksum(data)

def cases():
    ordinary=build_image({"A.TXT":b"abc","AZ":bytes(32768),"B0":bytes(65537),"EMPTY":b""})
    many=build_image({f"F{i:03}":b"" for i in range(17)})
    result=[("empty",8,build_image({})),("ordinary-wide",8,ordinary),
            ("cross-sector",8,many),("maximum",8,build_image({f"F{i:03}":b"" for i in range(256)}))]
    def corrupt(name, base, mutate, repair=True):
        image=bytearray(base)
        mutate(image)
        if repair:directory_checksum(image)
        result.append((name,4,image))
    # File checksum itself is opaque at mount, so only directory checksum fails.
    corrupt("directory checksum",ordinary,lambda d:put_word(d,270,0xF123),False)
    corrupt("marker",ordinary,lambda d:put_word(d,256,2))
    corrupt("first character",ordinary,lambda d:d.__setitem__(516,ord("-")))
    corrupt("high byte character",ordinary,lambda d:d.__setitem__(517,0xff))
    corrupt("name padding",ordinary,lambda d:d.__setitem__(516+5,ord("A")))
    corrupt("duplicate",ordinary,lambda d:d.__setitem__(slice(512+32+2,512+32+20),d[512+2:512+20]))
    def swap_names(d):
        a,b=512+15*32+2,512+16*32+2
        original=bytes(d[a:a+18]);d[a:a+18]=d[b:b+18];d[b:b+18]=original
    corrupt("cross-sector unsorted",many,swap_names)
    corrupt("overlap",ordinary,lambda d:put_word(d,272+10,2))
    corrupt("size sector count",ordinary,lambda d:put_word(d,272+11,1))
    corrupt("unused trailing slot",ordinary,lambda d:put_word(d,256+4*16,1))
    corrupt("empty extent",ordinary,lambda d:put_word(d,256+3*16+10,1))
    corrupt("extent overflow",ordinary,lambda d:put_word(d,272+13,256))
    image=bytearray(ordinary);put_word(image,4,struct.unpack_from("<H",image,8)[0]+1);header_checksum(image)
    result.append(("unaccounted data",4,image))
    result.append(("host read error",3,build_image({})))
    return result

def write_fixture(path):
    rows=[]
    for _,expected,image in cases():
        sectors=struct.unpack_from("<H",image,16)[0]
        block=bytes(image[:sectors*512]).ljust(17*512,b"\0")
        rows.append(f"{expected:04x}\n")
        rows.extend(f"{w[0]:04x}\n" for w in struct.iter_unpack("<H",block))
    path.write_text("".join(rows))
    return len(cases())

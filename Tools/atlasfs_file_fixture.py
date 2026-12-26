"""Fixed image plus expected entries for native bounded file-read RTL tests."""
import struct
from atlasfs import build_image, parse_image

def write_file_fixture(path):
    files={"A":b"abc","B":bytes(range(256))*2+b"Z","EMPTY":b"",
           "LARGE":bytes(4097),"MAX":bytes(range(256))*16}
    image=build_image(files)
    volume=parse_image(image)
    assert volume.total_sectors<=32 and struct.unpack_from("<H",image,12)[0]==1
    metadata=[]
    for e in volume.entries:
        metadata.extend([e.first_lba,e.sectors,e.size_bytes&0xffff,e.size_bytes>>16,e.checksum])
    block=image.ljust(32*512,b"\0")
    words=[w[0] for w in struct.iter_unpack("<H",block)]+metadata
    path.write_text("".join(f"{word:04x}\n" for word in words))

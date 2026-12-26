"""A two-directory-sector AtlasFS image and independent expected extents."""
import struct
from atlasfs import build_image, parse_image

def write_lookup_fixture(path):
    files={f"F{i:03}":bytes(i) for i in range(20)}
    files.update({"A":b"ABC","AZ":bytes(65537),"EMPTY":b"","Z-LAST":b"last"})
    image=build_image(files)
    volume=parse_image(image)
    assert struct.unpack_from("<H",image,12)[0]==2
    table={e.name:e for e in volume.entries}
    metadata=[]
    for name in ("A","AZ","EMPTY","Z-LAST"):
        e=table[name]
        metadata.extend([e.first_lba,e.sectors,e.size_bytes&0xffff,e.size_bytes>>16,e.checksum])
    words=[w[0] for w in struct.iter_unpack("<H",image[:3*512])]+metadata
    path.write_text("".join(f"{word:04x}\n" for word in words))

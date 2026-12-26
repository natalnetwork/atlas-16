"""Small actual AtlasFS volume for the native shell end-to-end RTL test."""
import struct
from atlasfs import build_image, parse_image

def write_shell_fixture(path):
    image=build_image({"A":b"Hello\nWorld","B":b"A\x01B","BAD":b"abc",
                       "EMPTY":b"","LARGE":bytes(4097)})
    volume=parse_image(image)
    assert [e.first_lba for e in volume.entries]==[2,3,4,0,5]
    assert volume.total_sectors<=16
    path.write_text("".join(f"{word[0]:04x}\n" for word in struct.iter_unpack("<H",image.ljust(16*512,b"\0"))))

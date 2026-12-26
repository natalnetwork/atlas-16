"""A canonical 17-name, two-sector directory volume for paginated CLI RTL."""
import struct
from atlasfs import build_image

def write_shell_dir_fixture(path):
    image=build_image({f"F{i:03}":b"" for i in range(17)})
    assert len(image)==3*512
    path.write_text("".join(f"{word[0]:04x}\n" for word in struct.iter_unpack("<H",image)))

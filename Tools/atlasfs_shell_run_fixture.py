"""Original, bounded executable and text fixtures for native RUN."""
import struct
from atlasfs import build_image
from test_atlas_program import image

def run_files():
    return {
        "A.ATX": image([(1,65),(17,0),(1,66),(17,0),(1,0xface),(0,0)]),
        "B.ATX": image([(1,88),(17,0),(1,31),(17,0),(1,0),(0,0)]),
        "C.ATX": image([(1,42),(0,0)]),
        "D.ATX": b"not ATX",
        "T.TXT": b"TEXT",
    }
def write_shell_run_fixture(path):
    raw=build_image(run_files());assert len(raw)==7*512
    path.write_text("".join(f"{word[0]:04x}\n" for word in struct.iter_unpack("<H",raw)))

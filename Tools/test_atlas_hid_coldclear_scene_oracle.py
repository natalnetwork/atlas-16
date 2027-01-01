#!/usr/bin/env python3
"""Independent functional exact-ROM scene/raster oracle, not RTL or board."""
import argparse,hashlib,zlib
from pathlib import Path
from test_atlas_45mhz_profile import boot_words
import atlas_45mhz_profile as profile
from atlas_hid_coldclear_experiment import coldclear,verify,BASE_PIN,PIN
from test_atlas_dos_scene_bank import CPU
from test_atlas_graphics_execute import A,B,SPAN

def sha(b):return hashlib.sha256(b).hexdigest()

def expected():
    raw,labels=boot_words()
    base=profile.retime_rom(raw)
    # Compatible with the previous production marker-only pin and later
    # historical marker-only function (never reinterpret the new pin).
    mark=getattr(profile,'physical_hid_marker_rom',profile.physical_hid_rom)(base)
    assert sha(mark)==BASE_PIN
    new=coldclear(mark);assert sha(new)==PIN
    assert verify(mark)==[2164,147316]
    frames=[]
    for image in (mark,new):
        m=CPU(labels,2)
        assert m.desktop(image)=='SHELL_START_OUTPUT'
        assert m.ram[188]==47 and m.ram[14051]==1 and m.front==0 and m.mode
        assert m.live[4]==0 and len(m.writes)==SPAN
        surf=A if m.front==0 else B
        # Functional scene oracle does not synthesize timing or pixels.
        rgb332=bytes(v for i in range(SPAN) for v in (m.writes[surf+i]>>8,m.writes[surf+i]&255))
        frames.append((rgb332,m.retires))
    assert frames[0]==frames[1]
    src,retired=frames[1]
    assert len(src)==854*480 and retired==1302245
    assert sha(src)=='e8b7d9100872acfb7efb62e2716c980b1b08ee2daa1cb6f54cacd965317c4ed9'
    # Independent integer nearest-neighbor and RGB332 expansion matching
    # the specified 854x480 -> 1280x720 mapping; no access to the RTL output.
    palette=[]
    for c in range(256):
        r,g,b=(c>>5)&7,(c>>2)&7,c&3
        palette.append(bytes(((r<<5)|(r<<2)|(r>>1),(g<<5)|(g<<2)|(g>>1),b*85)))
    xs=[x*427//640 for x in range(1280)]
    rows=[b''.join(palette[src[y*854+x]] for x in xs) for y in range(480)]
    ppm=b'P6\n1280 720\n255\n'+b''.join(rows[y*2//3] for y in range(720))
    assert len(ppm)==len(b'P6\n1280 720\n255\n')+1280*720*3
    assert sha(ppm)=='8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a'
    fixture=Path(__file__).resolve().parents[1]/'Spec/atlas_coldclear_scene_reference_v1.rgb332.zlib'
    assert zlib.decompress(fixture.read_bytes())==src
    return src,ppm,retired

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--expected-frame',type=Path);p.add_argument('--actual-frame',type=Path);a=p.parse_args()
    src,ppm,n=expected()
    print('PASS two exact ROM scenes identical',n,'retired',len(src),'source pixels','RGB332 SHA256',sha(src),'1280x720 PPM SHA256',sha(ppm),flush=True)
    if a.expected_frame:
        assert not a.expected_frame.exists() and not a.expected_frame.is_symlink()
        a.expected_frame.write_bytes(ppm)
    if a.actual_frame:
        assert a.actual_frame.is_file() and not a.actual_frame.is_symlink()
        actual=a.actual_frame.read_bytes()
        if actual!=ppm:
            header=b'P6\n1280 720\n255\n'
            assert actual.startswith(header) and len(actual)==len(ppm),'invalid native raster frame extent'
            a,b=actual[len(header):],ppm[len(header):]
            mismatch=[i for i in range(1280*720) if a[3*i:3*i+3]!=b[3*i:3*i+3]]
            raise AssertionError(f'actual pixel differences={len(mismatch)}, first (x,y)={[(i%1280,i//1280) for i in mismatch[:8]]}')
        print('PASS actual captured frame equals independent exact scene oracle, all 921600 pixels')
if __name__=='__main__':main()

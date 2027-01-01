#!/usr/bin/env python3
"""Synthetic report-only tests plus optional actual log review, no board."""
import hashlib,zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from review_atlas_hid_coldclear_experiment import PIN,BASE_PIN,EXPECTED_SCENE_SHA,review

def fixture():
    prefix='EXPERIMENTAL: isolated copied RTL pin only; production pin untouched '+PIN+'\n'
    def auth(wrong):
        desc='old-coldclear '+BASE_PIN if wrong else 'pinned '+PIN
        return (prefix+'Running actual exact typed ROM readback '+desc+'\nHID exact loader written 90112\nHID exact loader verified 90112\n'
            +f'PASS document board services lifetime=2 wrong={int(wrong)} typed=180228 checks={5322448 if wrong else 5322485} retires={0 if wrong else 1371111} HID=1 key_reads={0 if wrong else 1}\n')
    guard=''.join(f'DESKTOP GUARD page=0 PC={0x2000+i:04x} inst=f550 A=001b D=0000 M=0000 read=1\n' for i in range(53))
    guard+='DESKTOP GUARD page=0 PC=2a87 inst=f550 A=0ef8 D=0000 M=0000 read=1\n'
    guard+='DESKTOP GUARD page=0 PC=2acd inst=e305 A=2b03 D=0000 M=1e20 read=0\n'
    guard+='DESKTOP GUARD page=0 PC=2b02 inst=ea87 A=5ca3 D=000f M=xxxx read=0\n'
    partial='EXPERIMENTAL direct fixture only, NOT physical AFSM5 trust pin '+PIN+'\nPASS native VERSION typed through real guest HAL, exact response in text shadow, 65 checks\n'+guard
    full=partial+'PASS native DESKTOP typed through guest HAL; actual acknowledged mode, DDR writes 365024, visible pixel samples 50000 distinct from first 1000; not full frame compare\nPASS exact ROM boot DDR=1 checks=116 retired=6500000 key_reads=1 bank_reqs=30000 bank_writes=16000\n'
    cli=''.join(f'PASS 19 PC UBSan/ARM CLI cases; target-enable={x}, no actual device accessed\n' for x in (0,1))
    witness='PASS actual ADW1/CDC typed coherent observations and nonreused nonce\nPASS 60 typed actual witness client checks, 26 fault classes fail closed, no retry\n'
    return dict(accept=auth(False),reject=auth(True),desktop=full,cli=cli,witness=witness),partial

def main():
    rows,partial=fixture();count=0
    with TemporaryDirectory() as td:
        paths={n:Path(td)/(n+'.log') for n in rows}
        # Exact source-frame vector is compact and derived independently
        # by test_atlas_hid_coldclear_scene_oracle (both pinned ROM scenes).
        src=zlib.decompress((Path(__file__).resolve().parents[1]/'Spec/atlas_coldclear_scene_reference_v1.rgb332.zlib').read_bytes())
        assert len(src)==854*480
        def rgb(c):
            r,g,b=c>>5,(c>>2)&7,c&3
            return bytes((r*32+r*4+r//2,g*32+g*4+g//2,b*85))
        pixels=b''.join(rgb(src[(y*2//3)*854+x*427//640]) for y in range(720) for x in range(1280))
        different=sum(pixels[i:i+3]!=pixels[:3] for i in range(0,len(pixels),3))
        frame=Path(td)/'frame.ppm';frame.write_bytes(b'P6\n1280 720\n255\n'+pixels);digest=hashlib.sha256(frame.read_bytes()).hexdigest()
        assert digest==EXPECTED_SCENE_SHA
        full_log=rows['desktop']+f'NATIVE FRAME raster=1650x750 active=921600 different={different} misses=0\nPASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only\nPASS actual scanout PPM extent and SHA256 {digest}\n'
        def go(r,with_frame=False):
            nonlocal count
            count+=1
            for n,p in paths.items():p.write_text(r[n])
            result=review(paths,frame if with_frame else None)
            assert result['physical_access_allowed'] is result['boot_qualified'] is result['provider_qualified'] is False
            return result
        sample=go(rows);assert sample['desktop']['presentation_complete'] and not sample['ready_for_source_pin_review']
        assert go(dict(rows,desktop=full_log),True)['ready_for_source_pin_review']
        assert not go(dict(rows,desktop=partial))['ready_for_source_pin_review']
        def reject(n,v):
            try:go(dict(rows,**{n:v}))
            except ValueError:return
            raise AssertionError('unsafe evidence accepted '+n)
        for n,before,after in (
            ('accept',PIN,BASE_PIN),('accept','typed=180228','typed=180227'),
            ('accept','retires=1371111','retires=0'),('accept','verified 90112','verified 90111'),
            ('reject','old-coldclear','pinned'),('reject','retires=0','retires=1'),
            ('reject','key_reads=0','key_reads=1'),('desktop','M=0000 read=1','M=xxxx read=1'),
            ('desktop','D=0000 M=1e20 read=0','D=xxxx M=1e20 read=0'),
            ('desktop','DDR writes 365024','DDR writes 204959'),
            ('desktop','visible pixel samples 50000','visible pixel samples 999'),
            ('desktop','distinct from first 1000','distinct from first 0'),
            ('desktop','PASS exact ROM boot DDR=1','FAIL exact ROM boot DDR=1'),
            ('cli','target-enable=1','target-enable=0'),
            ('witness','26 fault classes','25 fault classes')):
            reject(n,rows[n].replace(before,after,1))
        reject('desktop',rows['desktop']+'FATAL: late failure\n')
        reject('accept',rows['accept']+'subprocess.TimeoutExpired: timeout\n')
        reject('desktop',partial+'PASS exact ROM boot DDR=1 checks=65 retired=1000000 key_reads=1 bank_reqs=1 bank_writes=1\n')
        reject('desktop',rows['desktop']+rows['desktop'])
        reject('desktop',full_log) # positive raster report but missing exact artifact
        for before,after in (('misses=0','misses=1'),('active=921600','active=921599'),
            (f'different={different} misses=0',f'different={different-1} misses=0'),(digest,'0'*64)):
            try:go(dict(rows,desktop=full_log.replace(before,after,1)),True)
            except ValueError:pass
            else:raise AssertionError('unsafe full raster accepted')
        # A self-consistent but different image still cannot qualify.
        alternate=bytearray(frame.read_bytes());alternate[-3]^=1
        frame.write_bytes(alternate);alt_digest=hashlib.sha256(alternate).hexdigest()
        try:go(dict(rows,desktop=full_log.replace(digest,alt_digest)),True)
        except ValueError:pass
        else:raise AssertionError('wrong scene with self-consistent digest accepted')
        frame.write_bytes(frame.read_bytes()[:-1])
        try:go(dict(rows,desktop=full_log),True)
        except ValueError:pass
        else:raise AssertionError('truncated frame accepted')
    print(f'PASS cold-clear experimental evidence review: {count} synthetic scenarios; no physical release')

if __name__=='__main__':main()

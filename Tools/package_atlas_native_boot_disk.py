#!/usr/bin/env python3
"""Deterministic read-only AtlasFS application image for protected GUI experiments.

Source/functional validation only. Not a bootable SD, FPGA image, or
physical release; the physical 45 MHz baseline is a different ROM pin.
"""
import argparse,hashlib,json,zipfile
from pathlib import Path
from atlasfs import build_image,parse_image
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlas_edit_app import editor_image
from atlas_native_writer_identity import expected_image as writer_image
from test_atlas_basic_app import compile_app
ROOT=Path(__file__).resolve().parents[1]
GUI_PIN='d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e'

def sha(b):return hashlib.sha256(b).hexdigest()

def content(font):
 sdk=ROOT/'Software/sdk';f=import_font(font,size=14,codepoints=range(32,127))
 return {'ATLAS.FNT':encode_font(f),'EDIT.ATX':editor_image(),'WRITER.ATX':writer_image(),
         'CALC.ATX':compile_app((sdk/'CALC.BAS').read_text()),'HELLO.BAS':(sdk/'HELLO.BAS').read_bytes()}

def build(font,out):
 assert not out.exists() and not out.is_symlink();files=content(font);raw=build_image(files);parsed=parse_image(raw)
 assert {e.name:e.data for e in parsed.entries}==files
 m=dict(format='AtlasFS-v1',logical_sector_bytes=512,image_bytes=len(raw),image_sectors=len(raw)//512,sha256=sha(raw),
        physical_access_allowed=False,bootable_sd=False,readonly=True,experimental_gui_source_sha256=GUI_PIN,
        entries=[dict(name=e.name,size=e.size_bytes,first_lba=e.first_lba,sectors=e.sectors,sha256=sha(e.data)) for e in parsed.entries])
 # A private reference media package is not a distributable physical ROM.
 instructions=('Atlas16 native application reference disk\n\n'
   'ATLAS16-BOOT.IMG is a read-only AtlasFS image, not a Linux/Windows bootable SD image.\n'
   'It contains exact Editor, Writer, Calc, the existing HELLO.BAS and font used in the protected GUI functional tests.\n'
   'The matching experimental GUI source profile is recorded in MANIFEST.json.\n'
   'The actual 45 MHz physical source candidate is separate. Do not write, program or map any physical hardware with this package.\n'
   'Native read-only sector adapter still requires actual provider, boot and physical qualification.\n').encode()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,b in (('ATLAS16-BOOT.IMG',raw),('MANIFEST.json',(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()),('START-HERE.txt',instructions)):
   info=zipfile.ZipInfo(name,date_time=(2027,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b)
 print(json.dumps(m,indent=2));return raw,m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();build(a.font,a.output)

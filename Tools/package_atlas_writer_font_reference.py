#!/usr/bin/env python3
"""Private reference AtlasFS disk with all three proven native Writer fonts."""
import argparse,hashlib,io,json,tarfile,zipfile
from pathlib import Path
from package_atlas_native_boot_disk import content
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlasfs import build_image,parse_image
from test_atlas_writer_render_frame import CANDIDATE_SHA
PINS={
 'ATLAS.FNT':('FreeSans.ttf','0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb','91aa5bbd14a1c7d866b76f6efe51b1072758a0e4303fd2de6e76e303c8c412e4'),
 'MONO.FNT':('FreeMono.ttf','1175cc31865a2a1bf011a7711ddab98302343bd679181b360a0e845774c61ecf','00447c497bde729f21fc1399d187fe4614f8b45877f5c6009d2ab920e49d5334'),
 'SERIF.FNT':('FreeSerif.ttf','12ee050384c99c97a6873708a3aebde3d795de8d8ed069b1a0e3274ab3e5be03','b39d2bcde19222a3513d6e16cbce06a9addf3bdaaa929c0afe06433703ec3552'),
}
def sha(x):return hashlib.sha256(x).hexdigest()
def build(font,license_path,gpl_path,out):
 assert not out.exists() and not out.is_symlink()
 files=content(font);sources={}
 for name,(filename,source_sha,resource_sha) in PINS.items():
  p=font.with_name(filename);source=p.read_bytes();assert sha(source)==source_sha
  resource=encode_font(import_font(p,size=14,codepoints=range(32,127)));assert sha(resource)==resource_sha
  if name=='ATLAS.FNT':assert files[name]==resource
  files[name]=resource;sources['fonts/'+filename]=source
 raw=build_image(files);parsed=parse_image(raw);assert {e.name:e.data for e in parsed.entries}==files
 manifest=dict(format='AtlasFS-v1',logical_sector_bytes=512,image_bytes=len(raw),image_sectors=len(raw)//512,sha256=sha(raw),physical_access_allowed=False,bootable_sd=False,readonly=True,
  experimental_gui_source_sha256=CANDIDATE_SHA,base_physical_test_image_unchanged=True,fonts={name:dict(file=p[0],source_sha256=p[1],afn1_sha256=p[2]) for name,p in PINS.items()},
  entries=[dict(name=e.name,size_bytes=e.size_bytes,first_lba=e.first_lba,sectors=e.sectors,sha256=sha(e.data)) for e in parsed.entries])
 readme=('Atlas16 Writer: Referenzdiskette mit drei AFN1-Schriften\n\n'
  'ATLAS16-FONTS.IMG ist ein lesbares AtlasFS-v1-Image, KEIN Bootmedium und keine Linux-/Windows-Partition. Nur in einem kompatiblen Atlas16-Simulator oder isolierten Testmodell mounten. Nicht auf eine physische SD schreiben.\n'
  'Die Viewer-Schriftwahl Sans / Mono / Serif verwendet die exakt gepinnten Ressourcen ATLAS.FNT / MONO.FNT / SERIF.FNT. Die ursprüngliche 27-Sektor-Referenzdisk und der separate physische 45-MHz-Quellkandidat bleiben unberührt.\n'
  'Schriften: GNU FreeFont, bitte beigefügte Copyright-/GPL-Dateien beachten. Die ursprünglichen TTFs sind in fonts/Original-TTF.tar.xz beigefügt, die Prüfsummen im Manifest. AFN1-Generator: Tools/atlas_atx3_gui_font.py, 14 Pixel, ASCII32–126. GNU FreeFont Quellen: https://savannah.gnu.org/projects/freefont/ und https://sources.debian.org/src/fonts-freefont/ (Debian Bookworm). Keine neue öffentliche Freigabe.\n').encode()
 font_archive=io.BytesIO()
 with tarfile.open(fileobj=font_archive,mode='w:xz',preset=9) as tar:
  for name,data in sources.items():
   info=tarfile.TarInfo(name);info.size=len(data);info.mtime=0;tar.addfile(info,io.BytesIO(data))
 entries={'ATLAS16-FONTS.IMG':raw,'MANIFEST.json':(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode(),'START-HIER.txt':readme,
 'fonts/COPYRIGHT.txt':license_path.read_bytes(),'fonts/GPL-3.txt':gpl_path.read_bytes(),'fonts/Original-TTF.tar.xz':font_archive.getvalue()}
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,data in entries.items():
   info=zipfile.ZipInfo(name,date_time=(2027,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and set(z.namelist())==set(entries)
  for name,val in entries.items():assert z.read(name)==val
  assert {e.name:e.data for e in parse_image(z.read('ATLAS16-FONTS.IMG')).entries}==files
  with tarfile.open(fileobj=io.BytesIO(z.read('fonts/Original-TTF.tar.xz')),mode='r:xz') as tar:
   assert set(tar.getnames())==set(sources)
   for name,data in sources.items():assert tar.extractfile(name).read()==data
 print(json.dumps(manifest,indent=2,sort_keys=True));return raw,manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--font',required=True,type=Path);p.add_argument('--copyright',required=True,type=Path);p.add_argument('--gpl',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();build(a.font,a.copyright,a.gpl,a.output)

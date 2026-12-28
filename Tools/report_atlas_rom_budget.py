#!/usr/bin/env python3
"""Measure current resident ROM footprint without changing the boot image."""
import argparse,hashlib,json,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from build_atx3_native import assembled
from hackasm import first_pass

def report(font):
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        profiles=[
          ("base",{}),("console",{"console":True}),("shell",{"shell_dir":True}),
          ("api",{"api":True}),("graphics",{"graphics_api":True}),
          ("desktop",{"desktop_font":font,"desktop_compact":True}),
          ("pointer",{"desktop_font":font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True}),
          ("combined",{"desktop_font":font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True,"sound_test":True,"monitor_import":True}),
          ("combined_cursor_compact",{"desktop_font":font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True,"cursor_compact":True,"sound_test":True,"monitor_import":True}),
          ("combined_scene_compact",{"desktop_font":font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True,"cursor_compact":True,"scene_compact":True,"sound_test":True,"monitor_import":True}),
          ("combined_all_compact",{"desktop_font":font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True,"cursor_compact":True,"scene_compact":True,"shell_compact":True,"sound_test":True,"monitor_import":True})
        ]
        rows={}
        for name,options in profiles:
            meta=build_boot(d/name,**options)
            rows[name]=dict(words=meta["rom_words"],sha256=hashlib.sha256((d/name/"atlas_boot.hex").read_bytes()).hexdigest())
        labs=first_pass((d/"combined/atlas_boot.asm").read_text().splitlines())
        words=rows["combined"]["words"];guest,labels=assembled();native=len(guest)-2
        # These labels are exact bounds of contiguous generated blocks.
        spans={}
        for name,first,last in [
            ("desktop_scene_draw","GFX_DEMO_DRAW","ATX_RUN"),
            ("shell_basic_responses","SHELL_HELP","SHELL_INIT"),
            ("cursor_tile_upload","GFX_CURSOR_TILE","GFX_CURSOR_TILE_FAILED")]:
            spans[name]={"start":labs[first],"end_exclusive":labs[last],"words":labs[last]-labs[first]}
        return dict(profiles=rows,capacity_words=32768,combined_free_words=32768-words,
                    isolated_atx3_words=native,naive_append_overflow_words=max(0,words+native-32768),
                    compact_cursor_saved_words=words-rows["combined_cursor_compact"]["words"],
                    compact_cursor_naive_merge_free_words=32768-rows["combined_cursor_compact"]["words"]-native,
                    compact_scene_saved_words=rows["combined_cursor_compact"]["words"]-rows["combined_scene_compact"]["words"],
                    compact_shell_saved_words=rows["combined_scene_compact"]["words"]-rows["combined_all_compact"]["words"],
                    all_compact_free_words=32768-rows["combined_all_compact"]["words"],
                    all_compact_naive_merge_free_words=32768-rows["combined_all_compact"]["words"]-native,
                    spans=spans,font_sha256=hashlib.sha256(Path(font).read_bytes()).hexdigest(),
                    note="Naive append is an arithmetic lower-bound exercise, not a linked executable; actual RAM map, native renderer/launcher/widget services and hardware fit remain unsolved.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",required=True,type=Path);a=p.parse_args()
    print(json.dumps(report(a.font),indent=2,sort_keys=True))

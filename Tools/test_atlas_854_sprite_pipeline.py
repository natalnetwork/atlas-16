#!/usr/bin/env python3
"""Real 854 logical-source tile loader/cache and actual 720p scaled raster."""
from pathlib import Path
import tempfile,subprocess,argparse
cli=argparse.ArgumentParser();cli.add_argument("--atomic",action="store_true");args=cli.parse_args()
root=Path(__file__).resolve().parents[1];hw=root/'Hardware';exp=hw/'experimental'
tool=root.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
src=[hw/n for n in ('atlas_sprite_pipeline.sv','atlas_sprite_tile_loader.sv','atlas_sprite_cache.sv','atlas_sprite_compositor.sv','atlas_vga_frame_mailbox.sv')]
src += [exp/'atlas_854_scanout.sv',exp/'tb_atlas_854_sprite_pipeline.sv']
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/'sprite.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012',f'-Ptb_atlas_854_sprite_pipeline.ATOMIC={int(args.atomic)}','-s','tb_atlas_854_sprite_pipeline','-o',str(out),*map(str,src)],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True,timeout=300)

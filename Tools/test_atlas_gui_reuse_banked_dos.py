"""Re-run unchanged DOS1d3b behavior and RTL on the combined GFX1c image."""
import argparse
from pathlib import Path
import test_atlas_dos_file_integration as native
import test_atlas_dos_file_integration_rtl as rtl
from atlas_gui_reuse_banked import build,components

def main(font,tool,*,cursor_overlay=False,writer_reuse=False):
    # Existing test fixtures keep the same public test observations,
    # mutation cases and data traces; only linked build changes.
    builder=build;component_builder=components
    if cursor_overlay:
        from atlas_cursor_overlay import build as builder,components as component_builder
    if writer_reuse:
        from atlas_writer_reuse import build as builder,components as component_builder
    native.build=builder
    native.components=component_builder
    native.main(font)
    rtl.build=builder
    rtl.main(font,tool)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument("--cursor-overlay",action="store_true");p.add_argument("--writer-reuse",action="store_true");a=p.parse_args()
    main(a.font,a.iverilog_root.resolve(),cursor_overlay=a.cursor_overlay,writer_reuse=a.writer_reuse)

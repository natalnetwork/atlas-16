"""Re-run unchanged DOS1d3b behavior and RTL on the combined GFX1c image."""
import argparse
from pathlib import Path
import test_atlas_dos_file_integration as native
import test_atlas_dos_file_integration_rtl as rtl
from atlas_gui_reuse_banked import build,components

def main(font,tool):
    # Existing test fixtures keep the same public test observations,
    # mutation cases and data traces; only linked build changes.
    native.build=build
    native.components=components
    native.main(font)
    rtl.build=build
    rtl.main(font,tool)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    main(a.font,a.iverilog_root.resolve())

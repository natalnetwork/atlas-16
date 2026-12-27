#!/usr/bin/env python3
"""Reset-safe client bridge and actual Atlas top with guarded DDR fixture."""
from pathlib import Path
import subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as d:
        for name,sources in [('tb_ddr_client_bridge',[hw/'atlas_ddr_client_bridge.sv']),('tb_atlas_ddr_top',sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))),('tb_atlas_boot_hold',sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')))]:
            dest=Path(d)/f'{name}.vvp'
            subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',name,'-o',str(dest),*map(str,sources),str(hw/f'{name}.sv')],check=True)
            subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(dest)],check=True)
        # Actual board opts into the diagnostic's falling-edge pixel clock.
        # Run the complete protected top against the identical DDR fixture.
        name='tb_atlas_ddr_top'
        sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        dest=Path(d)/'ddr_top_falling.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',name,'-Ptb_atlas_ddr_top.PIXEL_PHASE=1','-o',str(dest),*map(str,sources),str(hw/f'{name}.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(dest)],check=True)
        # Explicit experimental wide clock/profile, same protected DDR fixture.
        dest=Path(d)/'ddr_top_wide.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',name,'-Ptb_atlas_ddr_top.WIDE_720=1','-o',str(dest),*map(str,sources),str(hw/f'{name}.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(dest)],check=True)
if __name__=='__main__':main()

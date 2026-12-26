#!/usr/bin/env python3
"""Actual core PCM/IRQ output and separate full AV transport RTL."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    av=[hw/n for n in ('atlas_hdmi_av_transport.sv','atlas_hdmi_audio_link.sv','atlas_hdmi_audio_bridge.sv','atlas_audio_mailbox.sv','atlas_i2s_tx.sv','video_selftest/atlas_diag_hdmi_init.sv')]
    core=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
    with tempfile.TemporaryDirectory() as d:
        for name,sources in (('tb_atlas_hdmi_av_transport',av),('tb_atlas_hdmi_pcm_port',core)):
            out=Path(d)/f'{name}.vvp'
            subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',name,'-o',str(out),*map(str,sources),str(hw/f'{name}.sv')],check=True)
            subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
if __name__=='__main__':main()

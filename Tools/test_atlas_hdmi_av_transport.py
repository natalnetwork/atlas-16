#!/usr/bin/env python3
"""Actual core PCM/IRQ, all I2C profiles, AV transport and native pin launch."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    av=[hw/n for n in ('atlas_hdmi_av_transport.sv','atlas_hdmi_audio_link.sv','atlas_hdmi_audio_bridge.sv','atlas_audio_mailbox.sv','atlas_i2s_tx.sv','video_selftest/atlas_diag_hdmi_init.sv')]
    core=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
    tests=[('tb_atlas_hdmi_pcm_port',core,[]),
           ('tb_atlas_native720_hdmi_out',[hw/'hps_ddr_board/atlas_hps_ddr_board_top.sv'],[])]
    for h in (0,1):
        tests.append(('tb_atlas_hdmi_av_transport',av,[f'-Ptb_atlas_hdmi_av_transport.HD_720P={h}']))
    for a,w,h in ((0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,0,1)):
        tests.append(('tb_diag_hdmi_init',[av[-1]],[f'-Ptb_diag_hdmi_init.AUDIO_PROFILE={a}',f'-Ptb_diag_hdmi_init.WIDE_720={w}',f'-Ptb_diag_hdmi_init.HD_720P={h}']))
    with tempfile.TemporaryDirectory() as d:
        for i,(name,sources,args) in enumerate(tests):
            out=Path(d)/f'{i}-{name}.vvp'
            subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',name,*args,'-o',str(out),*map(str,sources),str(hw/f'{name}.sv')],check=True)
            subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
if __name__=='__main__':main()

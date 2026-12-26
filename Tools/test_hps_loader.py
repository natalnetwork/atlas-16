#!/usr/bin/env python3
"""Host loader fixtures plus actual CPU/ROM/Avalon co-simulation."""
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

# This is the board-independent Atlas extended RTL, not a generated HPS system.
TOP_FILES=[
    "hack_cpu.sv","atlas16_top.sv","atlas_mode.sv","atlas_video_clock.sv","hack_rom.sv",
    "hack_ram.sv","vga_ctrl_a.sv","vga_controller.sv","atlas_vga_commit.sv","uart.sv","rtc.sv","timer.sv",
    "hps_mailbox.sv","atlas_sector_mmio.sv","atlas_sector_transport.sv","sound_chip.sv","atlas_pcm_voice.sv",
    "atlas_midi_rx.sv","atlas_sprite_pipeline.sv","atlas_sprite_cache.sv","atlas_sprite_tile_loader.sv",
    "atlas_sprite_compositor.sv","blitter.sv","atlas_cpu_bank.sv","atlas_bank_window.sv","atlas_dma_word_bridge.sv",
    "atlas_mem_arbiter.sv","atlas_mem_burst_arbiter.sv","atlas_vga_pipeline.sv","atlas_vga_frame_mailbox.sv",
    "atlas_vga_prefetch.sv","atlas_vga_burst_prefetch.sv","atlas_vga_progress.sv","atlas_vga_line_pool.sv",
    "atlas_vga_line_slot.sv","atlas_irq_controller.sv","atlas_irq_vblank.sv",
    "hps_extended/atlas_hps_avalon_agent.sv","tb_hps_loader_cosim.sv"]

def main():
    with tempfile.TemporaryDirectory(prefix="atlas-hps-loader-") as directory:
        work=Path(directory)
        api=ROOT/"Software/tools/atlas_hps_loader.c"
        def build(testname,path):
            subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                            str(ROOT/"Tools"/testname),str(api),"-o",str(path)],check=True)
        executable=work/"fixture";build("test_hps_loader.c",executable)
        subprocess.run([str(executable)],check=True)
        host=work/"host";build("test_hps_loader_cosim.c",host)
        rtl_file=work/"rtl.vvp";lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        subprocess.run([str(TOOL/"bin/iverilog"),"-B",str(lib),"-g2005-sv","-s","tb_hps_loader_cosim",
                        "-o",str(rtl_file),*(str(HW/n) for n in TOP_FILES)],check=True)
        # DUT initialization warnings may precede the protocol response.
        rtl=subprocess.Popen([str(TOOL/"bin/vvp"),"-M",str(lib),str(rtl_file)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        cpu=subprocess.Popen([str(host)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert cpu.stdout and cpu.stdin and rtl.stdout and rtl.stdin
            for line in cpu.stdout:
                rtl.stdin.write(line);rtl.stdin.flush()
                reply=rtl.stdout.readline()
                while not reply.startswith("R ") and reply:
                    if not (reply.startswith("WARNING:") or "Scope:" in reply or "Time:" in reply):
                        raise RuntimeError("RTL protocol failed: "+repr(reply))
                    reply=rtl.stdout.readline()
                if not reply:raise RuntimeError("RTL exited before response")
                cpu.stdin.write(reply[2:]);cpu.stdin.flush()
            assert cpu.wait(timeout=10)==0
            rtl.stdin.close()
            assert rtl.wait(timeout=10)==0
        finally:
            for proc in (cpu,rtl):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=="__main__":
    main()

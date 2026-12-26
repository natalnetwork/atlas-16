#!/usr/bin/env python3
"""Run isolated XSD controller RTL benches; no physical SDRAM required."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root", type=Path)
    parser.add_argument("--graphics", action="store_true", help="also run four complete VGA frames with competing busmasters")
    parser.add_argument("--audio-graphics", action="store_true", help="also run VGA, two contenders and four PCM voices")
    parser.add_argument("--sprite-graphics", action="store_true", help="also run VGA, 16 sprites, four PCM voices and two contenders")
    args = parser.parse_args()
    default = root.parent / "toolchain/iverilog/usr"
    tool = args.iverilog_root or (default if default.exists() else None)
    if tool:
        tool = tool.resolve()
        lib = tool / "lib/x86_64-linux-gnu/ivl"
        compiler = [tool / "bin/iverilog", "-B", lib]
        simulator = [tool / "bin/vvp", "-M", lib]
    else:
        compiler, simulator = [shutil.which("iverilog")], [shutil.which("vvp")]
        if not all(compiler + simulator):
            parser.error("Icarus Verilog required; install it or specify --iverilog-root.")
    benches = {"tb_xsd_maintenance": ["atlas_xsd_maintenance.sv"],
               "tb_xsd_transfer": ["atlas_xsd_transfer.sv"],
               "tb_xsd_backend": ["atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv",
                                  "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"],
               "tb_xsd_phy": ["atlas_xsd_phy.sv", "atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv",
                              "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"],
               "tb_xsd_memdiag": ["sdram_selftest/atlas_xsd_memdiag_core.sv", "atlas_xsd_phy.sv",
                                  "atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv",
                                  "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"]}
    if args.graphics or args.audio_graphics or args.sprite_graphics:
        graphic_sources = [
            "vga_controller.sv", "atlas_vga_pipeline.sv", "atlas_vga_frame_mailbox.sv",
            "atlas_vga_prefetch.sv", "atlas_vga_burst_prefetch.sv", "atlas_vga_progress.sv",
            "atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv", "atlas_mem_burst_arbiter.sv",
            "atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv", "atlas_xsd_transfer.sv",
            "sim/xsd_command_model.sv"]
        if args.graphics: benches["tb_vga_xsd_pipeline"]=graphic_sources
        if args.audio_graphics: benches["tb_vga_xsd_audio_pipeline"]=graphic_sources+[
            "sound_chip.sv","atlas_pcm_voice.sv","atlas_midi_rx.sv","atlas_mem_arbiter.sv"]
        if args.sprite_graphics: benches["tb_vga_xsd_audio_sprite_pipeline"]=graphic_sources+[
            "sound_chip.sv","atlas_pcm_voice.sv","atlas_midi_rx.sv","atlas_mem_arbiter.sv",
            "atlas_sprite_pipeline.sv","atlas_sprite_cache.sv","atlas_sprite_tile_loader.sv","atlas_sprite_compositor.sv"]
    with tempfile.TemporaryDirectory() as tmp:
        for tb, sources in benches.items():
            binfile = Path(tmp) / (tb + ".vvp")
            files = [root / "Hardware" / s for s in sources+[tb+".sv"]]
            flags = ["-DATLAS_BEHAVIORAL_XSD_PHY"] if tb in ("tb_xsd_phy", "tb_xsd_memdiag") else []
            subprocess.run([str(v) for v in compiler + flags + ["-g2005-sv", "-s", tb, "-o", binfile] + files], check=True)
            subprocess.run([str(v) for v in simulator + [binfile]], check=True)
            if tb == "tb_xsd_phy":
                # Both the original 5.4ns device-only case and the 14ns
                # round-trip stress case must retain exact read alignment.
                subprocess.run([str(v) for v in compiler + flags +
                    ["-g2005-sv", "-s", tb, "-Ptb_xsd_phy.READ_DELAY_NS=5.4", "-o", binfile] + files], check=True)
                subprocess.run([str(v) for v in simulator + [binfile]], check=True)
        # Elaborate board top using mock forwarding; vendor ALTDDIO_OUT
        # and physical pins still need Quartus, not claimed here.
        top = "atlas_xsd_memdiag_top"
        qsf = (root / "Hardware/sdram_selftest/xsd_memdiag.qsf").read_text()
        import re
        assert not re.search(r"-to\s+\{", qsf)
        assert 'RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"' in qsf
        base = root / "Hardware/sdram_selftest"
        sources = [str((base / f).resolve()) for f in re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$", qsf, re.M)]
        assert len(sources) == 6
        subprocess.run([str(v) for v in compiler + ["-DATLAS_BEHAVIORAL_XSD_PHY", "-g2005-sv", "-s",top,"-o",str(Path(tmp) / "board.vvp")] + sources],check=True)
        print("PASS XSD RAM diagnostic board top elaboration (behavioral PHY, no Quartus)",flush=True)
if __name__ == "__main__":
    main()

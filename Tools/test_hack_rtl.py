#!/usr/bin/env python3
"""Run classic CPU differential and memory decoder simulations.

Usage: python3 Tools/test_hack_rtl.py [--iverilog-root /path/to/extracted/usr]
CPU differential bench drives instruction and memory inputs. Memory bench
adds Stage A and extended RAM/Screen/KBD decoders with the explicit behavioral
MLAB contract. Additional benches exercise ROM/loader, keyboard and video clock/reset.
The extended top is also elaborated for mode isolation; this does not
prove Intel primitive timing, generated Stage-A platform or hardware.
"""
from pathlib import Path
import argparse
import random
import re
import shutil
import subprocess
import tempfile

from hack_ref import Hack, alu, c_word
from test_hack_fetch import fetch_vectors

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOOL = ROOT.parent / "toolchain/iverilog/usr"


def vectors():
    """Expected signals before edge; A,D,PC after edge. Stimulus only uses ports."""
    h = Hack()
    rows = []

    def emit(instruction, mem_in=0):
        addr = h.a & 0x7fff
        # CPU bench supplies M directly as a port, not a memory DUT.
        if addr < 0x6000:
            h.write(addr, mem_in)
        elif addr == 0x6000:
            h.keyboard = mem_in
        writing = int(instruction >= 0xe000 and bool(instruction & 8))
        y = mem_in if (instruction & 0x9000) == 0x9000 else h.a
        expected_out = alu(h.d, y, (instruction >> 6) & 63)
        h.step(instruction)
        rows.append((instruction, mem_in, addr, writing, expected_out, h.a, h.d, h.pc))

    rng = random.Random(0xA716)
    values = [0, 1, 0xffff, 0x7fff, 0x8000, 0x8001, 0x5555, 0xaaaa]

    # Test each combination of 64 ALU controls, a, 8 destinations and 8 jumps.
    # Set A and D through ordinary instructions, including high-bit A aliases.
    for use_m in (False, True):
        for comp in range(64):
            for dest in range(8):
                for jump in range(8):
                    x = values[(comp + dest + jump) % len(values)]
                    address = rng.randrange(0x6000) | (0x8000 if jump & 1 else 0)
                    mem_in = values[(comp + jump) % len(values)] if dest & 1 else rng.randrange(65536)
                    emit(1)
                    emit(c_word(0b110000, 2, use_m=True), x)  # D=M
                    emit(2)
                    emit(c_word(0b110000, 4, use_m=True), address)  # A=M
                    emit(c_word(comp, dest, jump, use_m=use_m), mem_in)

    # Explicit all-jump sign matrix driven by D, plus simultaneous AMD/jump.
    for value in values[:6]:
        for jump in range(8):
            emit(1)
            emit(c_word(0b110000, 2, use_m=True), value)
            emit(42)
            emit(c_word(0b001100, 7, jump))
    emit(32767)
    emit(c_word(0b101010, 0, 7))  # PC = 32767
    emit(0)                         # PC wraps to 0
    assert h.pc == 0
    return rows


def run_checked(cmd, **kwargs):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run([str(i) for i in cmd], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root", type=Path,
                        help="usr directory of a locally extracted Icarus package")
    args = parser.parse_args()
    installed = args.iverilog_root or (DEFAULT_TOOL if DEFAULT_TOOL.exists() else None)
    if installed is not None:
        ivl = installed.resolve()
        libs = ivl / "lib/x86_64-linux-gnu/ivl"
        compiler = [ivl / "bin/iverilog", "-B", libs]
        simulator = [ivl / "bin/vvp", "-M", libs]
    else:
        compiler = [shutil.which("iverilog")]
        simulator = [shutil.which("vvp")]
        if not all(compiler + simulator):
            parser.error("Icarus Verilog is required; use --iverilog-root or install it.")
    with tempfile.TemporaryDirectory(prefix="atlas-hack-rtl-") as directory:
        work = Path(directory)
        rows = vectors()
        vf = work / "cpu.vec"
        with vf.open("w", encoding="ascii") as out:
            out.write(str(len(rows)) + "\n")
            for row in rows:
                out.write(" ".join(f"{value:04x}" for value in row) + "\n")
        print(f"Generated {len(rows)} deterministic instruction vectors.", flush=True)
        fetch_file = work / "fetch.vec"
        print(f"Generated {fetch_vectors(fetch_file)} retired ROM trace instructions.", flush=True)
        # Source wiring checks do not replace generated Platform Designer elaboration.
        for top, source in (("hack_top_a", "sys_rst"), ("atlas16_top", "rst")):
            top_text = (ROOT / "Hardware" / f"{top}.sv").read_text()
            clock_instance = r"atlas_video_clock\s+" if top == "hack_top_a" else r"atlas_video_clock\s*#\(\.PHASE_SHIFT_10NS\(PIXEL_PHASE_SHIFT\)\)\s+"
            clock_routes = r"\),\s*\.clk_25mhz\(clk_25mhz\),\s*\.pixel_rst\(pixel_rst\)\)" if top == "hack_top_a" else r"\),\s*\.clk_25mhz\(legacy_clk\),\s*\.pixel_rst\(legacy_pixel_rst\)\)"
            assert re.search(clock_instance + r"clkgen\s*\(\s*\.clk_50mhz\(clk\),\s*\.board_rst\(" + source + clock_routes, top_text), top
            pixel_reset = r"pixel_rst" if top == "hack_top_a" else r"video_rst \| !pixel_hack_plus \| \(NATIVE_720P!=0\)"
            renderer = r"vga_ctrl_a\s+" if top == "hack_top_a" else r"vga_controller\s*#\(\.WIDE_720\(WIDE_720\)\)\s+"
            assert re.search(renderer + r"vga_inst\s*\(\s*\.clk_25mhz\s*\(clk_25mhz\),\s*\.rst\s*\(" + pixel_reset + r"\)", top_text), top
            if top == "atlas16_top":
                assert "pixel_mode_sync <= {pixel_mode_sync[0],hack_plus};" in top_text
                assert "wire video_rst = pixel_rst | pixel_reset_extra;" in top_text
                assert "assign HDMI_TX_D  = pixel_hack_plus ?" in top_text
                assert not re.search(r"\.pixel_rst\s*\(pixel_rst\s*\|\s*!hack_plus", top_text)
            assert "clk_div" not in top_text, top
            reset_source = source if top == "hack_top_a" else "board_rst"
            reset_tail = r"\s*;" if top == "hack_top_a" else r"\s*\|\s*\(USE_HPS_DDR && HPS_DDR_PORT_RST\)\s*\|\s*\(\(!NATIVE_720P && WIDE_720 && !CLOCK_27_LOCKED\) \|\| \(NATIVE_720P && !CLOCK_720P_LOCKED\)\)\s*;"
            assert re.search(r"assign\s+" + reset_source + r"\s*=\s*~KEY\[0\]" + reset_tail, top_text), top
            if top == "atlas16_top":
                assert "PIXEL_PHASE_SHIFT=0" in top_text and "WIDE_720=0" in top_text and "NATIVE_720P=0" in top_text
                assert "assign clk_25mhz=legacy_clk;" in top_text and "assign pixel_rst=legacy_pixel_rst;" in top_text
                assert "assign clk_25mhz=CLOCK_27;" in top_text and "assign clk_25mhz=CLOCK_720P;" in top_text
                assert ".PIXEL_PHASE_SHIFT(1)" in (ROOT / "Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv").read_text()
                assert ".board_rst(board_rst), .dip(SW[0])" in top_text
                assert ".system_rst(rst)" in top_text and ".rst(video_rst | pixel_hack_plus | (NATIVE_720P!=0))" in top_text
        qsf = (ROOT / "Hardware/stage_a/hack.qsf").read_text()
        sdc = (ROOT / "Hardware/stage_a/hack.sdc").read_text()
        assert "SYSTEMVERILOG_FILE ../atlas_video_clock.sv" in qsf
        assert "[get_registers {*clkgen|clk_div}]" in sdc
        assert "set_clock_groups -asynchronous" not in sdc
        print("PASS video clock/reset source wiring and constraint intent (not Quartus)", flush=True)
        for tb in ("tb_hack_cpu", "tb_hack_vectors", "tb_hack_memory", "tb_hack_sync_ram", "tb_hack_fetch", "tb_hps_keyboard", "tb_video_clock", "tb_atlas_mode", "tb_bank_window", "tb_cpu_bank", "tb_atlas_bank_top", "tb_atlas_video_top", "tb_atlas_video_wide_top", "tb_atlas_xsd_top", "tb_atlas_irq_top", "tb_atlas_irq_controller", "tb_hack_irq_cpu", "tb_irq_vblank_cdc", "tb_irq_device_events", "tb_atlas_pcm_voice", "tb_atlas_midi_rx", "tb_atlas_sound", "tb_atlas_i2s_tx", "tb_atlas_audio_mailbox", "tb_atlas_hdmi_audio_bridge", "tb_atlas_hdmi_audio_link", "tb_atlas_audio_top", "tb_atlas_uart", "tb_atlas_uart_top", "tb_atlas_rtc", "tb_atlas_rtc_top", "tb_hps_mailbox_loader", "tb_atlas_sector_transport", "tb_atlas_sector_mmio", "tb_atlas_storage_top", "tb_atlas_sprite_top", "tb_atlas_sprite_compositor", "tb_atlas_sprite_tile_loader", "tb_atlas_sprite_cache", "tb_atlas_sprite_pipeline", "tb_scanout", "tb_vga_commit", "tb_vga_line_slot", "tb_vga_line_pool", "tb_vga_frame_mailbox", "tb_vga_prefetch", "tb_vga_progress", "tb_vga_pipeline"):
            image = work / f"{tb}.vvp"
            sources = [ROOT / "Hardware/hack_cpu.sv", ROOT / f"Hardware/{tb}.sv"]
            flags = []
            if tb in ("tb_hack_memory", "tb_hack_fetch", "tb_hps_keyboard"):
                flags = ["-DATLAS_BEHAVIORAL_RAM"]
                sources.extend(ROOT / "Hardware" / name for name in
                               ("hack_ram_a.sv", "mlab_sdp.sv"))
            if tb == "tb_hack_memory":
                sources.append(ROOT / "Hardware/hack_ram.sv")
            if tb == "tb_hack_sync_ram":
                sources.extend(ROOT / "Hardware" / name for name in ("hack_ram.sv", "vga_ctrl_a.sv"))
            if tb == "tb_hps_keyboard":
                sources.append(ROOT / "Hardware/hps_loader/hps_rom_loader.sv")
            if tb == "tb_hack_fetch":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("hack_rom.sv", "hps_loader/hps_rom_loader.sv"))
            if tb == "tb_vga_pipeline":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("vga_controller.sv", "atlas_vga_pipeline.sv", "atlas_vga_frame_mailbox.sv",
                                "atlas_vga_prefetch.sv", "atlas_vga_burst_prefetch.sv", "atlas_vga_progress.sv", "atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv",
                                "atlas_mem_arbiter.sv"))
            if tb == "tb_vga_progress":
                sources.append(ROOT / "Hardware/atlas_vga_progress.sv")
            if tb == "tb_vga_prefetch":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("atlas_vga_prefetch.sv", "atlas_vga_line_slot.sv"))
            if tb == "tb_vga_frame_mailbox":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("atlas_vga_frame_mailbox.sv", "vga_controller.sv"))
            if tb == "tb_vga_line_pool":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv", "vga_controller.sv"))
            if tb == "tb_vga_line_slot":
                sources.append(ROOT / "Hardware/atlas_vga_line_slot.sv")
            if tb == "tb_vga_commit":
                sources.append(ROOT / "Hardware/atlas_vga_commit.sv")
            if tb == "tb_scanout":
                sources.append(ROOT / "Hardware/vga_controller.sv")
            if tb == "tb_video_clock":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("atlas_video_clock.sv", "vga_ctrl_a.sv", "vga_controller.sv"))
            if tb in ("tb_atlas_mode", "tb_atlas_bank_top", "tb_atlas_video_top", "tb_atlas_video_wide_top", "tb_atlas_xsd_top", "tb_atlas_irq_top", "tb_atlas_audio_top", "tb_atlas_sprite_top", "tb_atlas_uart_top", "tb_atlas_rtc_top", "tb_atlas_storage_top"):
                sources.extend(ROOT / "Hardware" / name for name in
                               ("atlas16_top.sv", "atlas_mode.sv", "atlas_video_clock.sv",
                                "hack_rom.sv", "hack_ram.sv", "vga_ctrl_a.sv",
                                "vga_controller.sv", "atlas_vga_commit.sv", "uart.sv", "rtc.sv", "timer.sv",
                                "hps_mailbox.sv", "atlas_sector_mmio.sv", "atlas_sector_transport.sv", "sound_chip.sv", "atlas_pcm_voice.sv", "atlas_midi_rx.sv", "atlas_sprite_pipeline.sv", "atlas_sprite_cache.sv",
                                "atlas_sprite_tile_loader.sv", "atlas_sprite_compositor.sv", "blitter.sv",
                                "atlas_cpu_bank.sv", "atlas_bank_window.sv",
                                "atlas_dma_word_bridge.sv", "atlas_mem_arbiter.sv", "atlas_mem_burst_arbiter.sv",
                                "atlas_vga_pipeline.sv", "atlas_vga_frame_mailbox.sv",
                                "atlas_vga_prefetch.sv", "atlas_vga_burst_prefetch.sv", "atlas_vga_progress.sv", "atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv",
                                "atlas_irq_controller.sv", "atlas_irq_vblank.sv"))
            if tb == "tb_atlas_irq_controller":
                sources.append(ROOT / "Hardware/atlas_irq_controller.sv")
            if tb == "tb_irq_vblank_cdc":
                sources.append(ROOT / "Hardware/atlas_irq_vblank.sv")
            if tb == "tb_irq_device_events":
                sources.extend(ROOT / "Hardware" / n for n in ("timer.sv","blitter.sv"))
            if tb == "tb_atlas_sprite_cache":
                sources.append(ROOT / "Hardware/atlas_sprite_cache.sv")
            if tb == "tb_atlas_sprite_pipeline":
                sources.extend(ROOT / "Hardware" / n for n in ("atlas_sprite_pipeline.sv","atlas_sprite_cache.sv",
                                "atlas_sprite_tile_loader.sv","atlas_sprite_compositor.sv","atlas_vga_frame_mailbox.sv"))
            if tb == "tb_atlas_sprite_tile_loader":
                sources.append(ROOT / "Hardware/atlas_sprite_tile_loader.sv")
            if tb == "tb_atlas_sprite_compositor":
                sources.append(ROOT / "Hardware/atlas_sprite_compositor.sv")
            if tb == "tb_atlas_pcm_voice":
                sources.append(ROOT / "Hardware/atlas_pcm_voice.sv")
            if tb == "tb_atlas_midi_rx":
                sources.append(ROOT / "Hardware/atlas_midi_rx.sv")
            if tb == "tb_atlas_rtc":
                sources.append(ROOT / "Hardware/rtc.sv")
            if tb == "tb_hps_mailbox_loader":
                sources.append(ROOT / "Hardware/hps_mailbox.sv")
            if tb == "tb_atlas_sector_transport":
                sources.append(ROOT / "Hardware/atlas_sector_transport.sv")
            if tb == "tb_atlas_sector_mmio":
                sources.extend(ROOT / "Hardware" / n for n in ("atlas_sector_transport.sv","atlas_sector_mmio.sv"))
            if tb == "tb_atlas_uart":
                sources.extend(ROOT / "Hardware" / n for n in ("uart.sv","atlas_midi_rx.sv"))
            if tb == "tb_atlas_sound":
                sources.extend(ROOT / "Hardware" / n for n in ("sound_chip.sv","atlas_pcm_voice.sv","atlas_midi_rx.sv","atlas_mem_arbiter.sv"))
            if tb == "tb_atlas_i2s_tx":
                sources.append(ROOT / "Hardware/atlas_i2s_tx.sv")
            if tb == "tb_atlas_audio_mailbox":
                sources.append(ROOT / "Hardware/atlas_audio_mailbox.sv")
            if tb in ("tb_atlas_hdmi_audio_bridge", "tb_atlas_hdmi_audio_link"):
                sources.extend(ROOT / "Hardware" / n for n in ("atlas_hdmi_audio_bridge.sv","atlas_i2s_tx.sv","atlas_audio_mailbox.sv"))
            if tb == "tb_atlas_hdmi_audio_link":
                sources.append(ROOT / "Hardware/atlas_hdmi_audio_link.sv")
            if tb in ("tb_atlas_xsd_top","tb_atlas_irq_top","tb_atlas_audio_top","tb_atlas_sprite_top"):
                flags.append("-DATLAS_BEHAVIORAL_XSD_PHY")
                sources.extend(ROOT / "Hardware" / s for s in
                               ("atlas_xsd_backend.sv", "atlas_xsd_phy.sv", "atlas_xsd_maintenance.sv",
                                "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"))
            if tb in ("tb_bank_window", "tb_cpu_bank"):
                sources.append(ROOT / "Hardware/atlas_bank_window.sv")
            if tb == "tb_cpu_bank":
                sources.extend(ROOT / "Hardware" / name for name in
                               ("hack_rom.sv", "atlas_cpu_bank.sv"))
            run_checked(compiler + ["-g2005-sv", "-s", tb, "-o", image] + flags + sources)
            vector_args = ([f"+vectors={vf}"] if tb == "tb_hack_vectors" else
                           [f"+fetch_vectors={fetch_file}"] if tb == "tb_hack_fetch" else [])
            run_checked(simulator + [image] + vector_args)
            if tb in ("tb_hack_vectors", "tb_hack_fetch"):
                run_checked(simulator + [image] + vector_args + ["+stall"])
            if tb == "tb_atlas_mode":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_mode.PIXEL_PHASE_SHIFT=1","-o",image] + sources)
                run_checked(simulator + [image])
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_mode.TEXT_PROFILE=1","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_uart":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_uart.BIT_CYCLES=434","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_audio_top":
                run_checked(compiler + flags + ["-g2005-sv","-s",tb,"-Ptb_atlas_audio_top.USE_XSD=0","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_hdmi_audio_link":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_hdmi_audio_link.SYS_HALF=34","-Ptb_atlas_hdmi_audio_link.AUDIO_HALF=14","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_audio_mailbox":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_audio_mailbox.SYS_HALF=34","-Ptb_atlas_audio_mailbox.AUDIO_HALF=14","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_irq_top":
                run_checked(compiler + flags + ["-g2005-sv","-s",tb,"-Ptb_atlas_irq_top.USE_XSD=1","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_atlas_sprite_cache":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_atlas_sprite_cache.SYS_HALF=34","-Ptb_atlas_sprite_cache.PIX_HALF=14","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_irq_vblank_cdc":
                run_checked(compiler + ["-g2005-sv","-s",tb,"-Ptb_irq_vblank_cdc.SYS_HALF=34","-Ptb_irq_vblank_cdc.PIX_HALF=14","-o",image] + sources)
                run_checked(simulator + [image])
            if tb == "tb_hack_irq_cpu":
                run_checked(compiler + ["-g2005-sv", "-s", tb, "-Ptb_hack_irq_cpu.SYNC=0", "-o", image] + sources)
                run_checked(simulator + [image])
            if tb in ("tb_vga_frame_mailbox", "tb_vga_progress"):
                run_checked(compiler + ["-g2005-sv", "-s", tb,
                            f"-P{tb}.SYS_HALF=17", f"-P{tb}.PIX_HALF=7",
                            "-o", image] + sources)
                run_checked(simulator + [image])

        # Exercise single-master and non-power-of-two round-robin geometry.
        for masters in (1, 3, 5):
            image = work / f"tb_mem_arbiter_{masters}.vvp"
            run_checked(compiler + ["-g2005-sv", "-s", "tb_mem_arbiter",
                                   f"-Ptb_mem_arbiter.N={masters}", "-o", image] +
                        [ROOT / "Hardware/atlas_mem_arbiter.sv", ROOT / "Hardware/tb_mem_arbiter.sv"])
            run_checked(simulator + [image])

        # True slot fill with full and non-dividing burst quantum; verify
        # line tails, held commands, every confirmed beat and cancellation.
        for quantum,wide,align in ((32,0,0),(7,0,0),(32,1,1)):
            image = work / f"tb_vga_burst_prefetch_{quantum}_{wide}_{align}.vvp"
            run_checked(compiler + ["-g2005-sv", "-s", "tb_vga_burst_prefetch",
                                   f"-Ptb_vga_burst_prefetch.QUANTUM={quantum}",
                                   f"-Ptb_vga_burst_prefetch.WIDE={wide}",f"-Ptb_vga_burst_prefetch.ALIGN={align}","-o", image] +
                        [ROOT / "Hardware/atlas_vga_burst_prefetch.sv",
                         ROOT / "Hardware/atlas_vga_line_slot.sv",
                         ROOT / "Hardware/tb_vga_burst_prefetch.sv"])
            run_checked(simulator + [image])

        # Production-ratio complete raster with burst video and two
        # independently saturated one-word competitors.
        image = work / "tb_vga_burst_pipeline.vvp"
        run_checked(compiler + ["-g2005-sv", "-s", "tb_vga_burst_pipeline", "-o", image] +
                    [ROOT / "Hardware" / name for name in
                     ("tb_vga_burst_pipeline.sv", "vga_controller.sv", "atlas_vga_pipeline.sv",
                      "atlas_vga_frame_mailbox.sv", "atlas_vga_burst_prefetch.sv",
                      "atlas_vga_progress.sv", "atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv",
                      "atlas_mem_burst_arbiter.sv")])
        run_checked(simulator + [image])

        # Bounded read bursts with streamed responses and fail-stop framing.
        for masters in (1, 3, 5):
            image = work / f"tb_mem_burst_arbiter_{masters}.vvp"
            run_checked(compiler + ["-g2005-sv", "-s", "tb_mem_burst_arbiter",
                                   f"-Ptb_mem_burst_arbiter.N={masters}", "-o", image] +
                        [ROOT / "Hardware/atlas_mem_burst_arbiter.sv",
                         ROOT / "Hardware/tb_mem_burst_arbiter.sv"])
            run_checked(simulator + [image])

        # Simulation-only sparse backend; deliberately not a board source.
        image = work / "tb_shared_memory.vvp"
        run_checked(compiler + ["-g2005-sv", "-s", "tb_shared_memory", "-o", image] +
                    [ROOT / "Hardware" / name for name in
                     ("hack_cpu.sv", "hack_rom.sv", "atlas_cpu_bank.sv", "atlas_bank_window.sv",
                      "atlas_mem_arbiter.sv", "sim/atlas_sparse_memory.sv", "tb_shared_memory.sv")])
        run_checked(simulator + [image])

        # Existing device request conventions need distinct re-arming tests.
        for level in (0, 1):
            image = work / f"tb_dma_word_bridge_{level}.vvp"
            run_checked(compiler + ["-g2005-sv", "-s", "tb_dma_word_bridge",
                                   f"-Ptb_dma_word_bridge.LEVEL={level}", "-o", image] +
                        [ROOT / "Hardware/atlas_dma_word_bridge.sv", ROOT / "Hardware/tb_dma_word_bridge.sv"])
            run_checked(simulator + [image])

        image = work / "tb_blitter_dma.vvp"
        run_checked(compiler + ["-g2005-sv", "-s", "tb_blitter_dma", "-o", image] +
                    [ROOT / "Hardware" / name for name in
                     ("blitter.sv", "atlas_dma_word_bridge.sv", "atlas_mem_arbiter.sv",
                      "sim/atlas_sparse_memory.sv", "tb_blitter_dma.sv")])
        run_checked(simulator + [image])


if __name__ == "__main__":
    main()

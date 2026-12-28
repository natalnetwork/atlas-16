#!/usr/bin/env python3
"""Full lifecycle mock, real profile-mux RTL, and C↔actual top co-simulation."""
from pathlib import Path
import tempfile,subprocess,argparse,sys,struct,hashlib
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--native-shell',action='store_true');cli.add_argument('--native-api',action='store_true');cli.add_argument('--native-text854',action='store_true');cli.add_argument('--native-text720',action='store_true');cli.add_argument('--native-mode',action='store_true');cli.add_argument('--integrated-native',action='store_true');split=cli.add_mutually_exclusive_group();split.add_argument('--mode-only',action='store_true');split.add_argument('--files-only',action='store_true');split.add_argument('--graphics-only',action='store_true');split.add_argument('--monitor-only',action='store_true');split.add_argument('--monitor-buffer-only',action='store_true');split.add_argument('--monitor-symbols-only',action='store_true');split.add_argument('--native-pointer',action='store_true');cli.add_argument('--native-catalog',action='store_true');cli.add_argument('--native-basic',action='store_true');cli.add_argument('--native-control',action='store_true');args=cli.parse_args();
    if args.native_control:args.native_basic=True
    if args.monitor_only or args.monitor_buffer_only or args.monitor_symbols_only:args.native_text720=True
    if args.graphics_only or args.native_pointer:args.integrated_native=True
    if (args.mode_only or args.files_only) and not args.integrated_native:cli.error("split native tests require --integrated-native")
    if args.integrated_native:args.native_text720=True;args.native_mode=True
    if args.native_text854 and args.native_text720:cli.error("select one text renderer")
    if args.native_mode and not args.native_text720:cli.error("native MODE requires native text720")
    text_profile=args.native_text854 or args.native_text720;args.native_api=args.native_api or text_profile or args.native_basic;args.native_shell=args.native_shell or args.native_api or args.native_catalog
    if args.native_pointer:args.native_shell=False
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for name in ('test_ddr_full_host','test_ddr_full_host_cosim','test_ddr_full_guest_exchange'):
            subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',str(ROOT/'Tools'/f'{name}.c'),str(ROOT/'Software/tools/atlas_ddr_full_host.c'),str(ROOT/'Software/tools/atlas_hps_loader.c'),str(ROOT/'Software/tools/atlas_ddr_exchange.c'),str(ROOT/'Software/tools/atlas_mouse_input.c'),str(ROOT/'Software/tools/atlas_terminal_input.c'),str(ROOT/'Software/tools/atlas_sector_service.c'),str(ROOT/'Software/tools/atlas_disk_image.c'),'-o',str(d/name)],check=True)
        subprocess.run([str(d/'test_ddr_full_host')],check=True)
        p=d/'profile.vvp';subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_ddr_full_profile','-o',str(p),str(hw/'atlas_ddr_full_profile.sv'),str(hw/'tb_ddr_full_profile.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(p)],check=True)
        exe=d/'rtl.vvp';sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        text_args=[]
        if text_profile:
            exp=hw/'experimental';sources += [exp/n for n in ('atlas_854_scanout.sv','atlas_854_text_mode.sv','atlas_854_text_mmio.sv')]
            text_args=['-Ptb_ddr_full_host_cosim.TEXT_PROFILE=1',f'-Ptb_ddr_full_host_cosim.FONT_FILE="{exp/"atlas_text8x14.hex"}"']
            if args.native_text720:
                sources += [exp/n for n in ('atlas_720_cell_coords.sv','atlas_720_text_mode.sv')]
                text_args=['-Ptb_ddr_full_host_cosim.TEXT_PROFILE=2',f'-Ptb_ddr_full_host_cosim.FONT_FILE="{exp/"atlas_native12x21.hex"}"']
                if args.native_mode:
                    sources += [exp/n for n in ('atlas_720_display_mmio.sv','atlas_720_display_select.sv')]
                    text_args.append('-Ptb_ddr_full_host_cosim.MODE_PROFILE=1')
        if args.integrated_native:
            sources=sorted(set(sources)|set(exp.glob('atlas_*.sv')))
            text_args.append('-Ptb_ddr_full_host_cosim.INTEGRATED_NATIVE=1')
            if args.graphics_only:text_args.append('-Ptb_ddr_full_host_cosim.GFX_PROFILE=1')
            if args.native_pointer:text_args.append('-Ptb_ddr_full_host_cosim.NATIVE_POINTER=1')
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012',*text_args,'-DATLAS_BEHAVIORAL_XSD_PHY' ,'-I',str(hw),'-s','tb_ddr_full_host_cosim','-o',str(exe),*map(str,sources),str(hw/'hps_extended/atlas_hps_avalon_agent.sv'),str(hw/'tb_ddr_full_host_cosim.sv')],check=True)
        rtl=subprocess.Popen([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        sys.path.insert(0,str(ROOT/'Software/tools'))
        # Assemble using the repository assembler, not handwritten opcode guesses.
        guest_source=ROOT/'Tools/atlas_exchange_guest.asm'
        if args.native_pointer:
            source=guest_source.read_text()
            hook="""@132
M=0
@133
M=0
@MOUSE_INIT_DONE
D=A
@14070
M=D
@GFX_DESKTOP_INPUT_INIT
0;JMP
(MOUSE_INIT_DONE)
(WAIT_KEY)
@MOUSE_TEST_DONE
D=A
@14056
M=D
@DESKTOP_MOUSE_SAMPLE
0;JMP
(MOUSE_TEST_DONE)
@14057
D=M
@MOUSE_TEST_KEY
D;JNE
@14061
D=M
@127
M=D
@14058
D=M
@128
M=D
@14059
D=M
@129
M=D
@14060
D=M
@130
M=D
(MOUSE_TEST_KEY)
@MOUSE_INPUT_RETURN
D=A
@14070
M=D
@GFX_DESKTOP_INPUT_POLL
0;JMP
(MOUSE_INPUT_RETURN)
@14071
D=M
@MOUSE_INPUT_NO_EVENT
D;JEQ
@132
M=D
@133
M=M+1
(MOUSE_INPUT_NO_EVENT)
"""
            if source.count("(WAIT_KEY)\n")!=1:raise ValueError('mouse guest anchor drift')
            source=source.replace("(WAIT_KEY)\n",hook,1)
            guest_source=d/'pointer-guest.asm';from atlas_desktop_input_asm import input_asm
            guest_source.write_text(source+'\n'+(ROOT/'Software/os/desktop_mouse_sample.asm').read_text()+'\n'+input_asm())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(guest_source),'-o',str(d/'guest.hack')],check=True)
        (d/'guest.hex').write_text(''.join(f'{int(x,2):04x}\n' for x in (d/'guest.hack').read_text().splitlines()))
        folder=d/'files';folder.mkdir();(folder/'LETTER.TXT').write_bytes(b'Atlas16 PC exchange\r\n')
        subprocess.run([sys.executable,str(ROOT/'Software/tools/atlas_exchange.py'),'snapshot',str(folder),str(d/'exchange.img')],check=True)
        if args.native_shell:
            from build_atlas_os_boot import build_boot
            from atlas_console_font import font_words
            from atlas_exchange import snapshot_folder,publish_snapshot
            (folder/'LETTER.TXT').write_bytes(b'WINDOWS AND LINUX SAY HELLO\n')
            ins=[i for c in b'PC EXCHANGE DEMO\n' for i in [(1,c),(17,0)]]+[(1,42),(0,0)]
            (folder/'HELLO.ATX').write_bytes(struct.pack('<4s6H',b'ATX1',1,16,len(ins),0,4096,0)+b''.join(struct.pack('<HH',*i) for i in ins))
            if args.native_api:
                sys.path.insert(0,str(ROOT/'Software/sdk'))
                if args.native_basic:
                    from atlas_basic import compile_source
                    source=ROOT/'Software/sdk'/('LOOPDEMO.BAS' if args.native_control else 'HELLO.BAS')
                else:
                    from atlas_python import compile_source
                    source=ROOT/'Software/sdk/HELLO.py'
                (folder/'HELLO.ATX').write_bytes(compile_source(source.read_text()))
            if args.graphics_only:
                from atlas_python import compile_source as compile_graphics
                (folder/'HELLO.ATX').write_bytes(compile_graphics((ROOT/'Software/sdk/GFXDEMO.py').read_text(),graphics=True))
                (folder/'BAD.ATX').write_bytes(compile_graphics('import atlasos\natlasos.gfx_clear(3)\nexit(42)',graphics=True))
                (folder/'LETTER.TXT').unlink()
            if args.native_catalog:
                catalog=d/'catalog';catalog.mkdir(mode=0o700)
                first=publish_snapshot(folder,catalog);img=catalog/first['filename']
            else:
                img=d/'native-exchange.img';snapshot_folder(folder,img)
            build_boot(d/'native-rom',shell_run=True,api=args.native_api,text854=text_profile,display720=args.native_mode,graphics_api=args.graphics_only,monitor=args.monitor_only or args.monitor_buffer_only,monitor_symbols=args.monitor_symbols_only)
            font=d/'font.hex';font.write_text(''.join(f'{w:04x}\n' for w in font_words()))
            command=[str(d/'test_ddr_full_guest_exchange'),str(d/'native-rom/atlas_boot.hex'),str(img),str(font)]
            if args.native_api:command.append('12345' if args.native_control else 'HELLO ATLAS16')
            elif args.native_catalog:command.append('PC EXCHANGE DEMO')
            if text_profile:command.append('--text720' if args.native_text720 else '--text854')
            if args.native_catalog:command.append('--catalog')
            if args.native_mode:command.append('--mode720')
            if args.integrated_native:command.append('--integrated-native')
            if args.mode_only:command.append('--mode-only')
            if args.files_only:command.append('--files-only')
            if args.graphics_only:command.append('--graphics-only')
            if args.monitor_only:command.append('--monitor-only')
            if args.monitor_buffer_only:command.append('--monitor-buffer-only')
            if args.monitor_symbols_only:command.append('--monitor-symbols-only')
        else:
            img=d/'exchange.img';command=[str(d/'test_ddr_full_host_cosim'),str(d/'guest.hex'),str(img)]
            if args.native_pointer:command.append('--pointer')
        digest=hashlib.sha256(img.read_bytes()).digest()
        host=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert rtl.stdin and rtl.stdout and host.stdin and host.stdout
            catalog_published=False
            for line in host.stdout:
                if line=='PUBLISH\n':
                    assert args.native_catalog and not catalog_published
                    (folder/'LETTER.TXT').write_bytes(b'NEW SNAPSHOT NOT ACTIVE\n')
                    second=publish_snapshot(folder,catalog)
                    assert second['created'] and second['sha256']!=first['sha256']
                    assert hashlib.sha256(img.read_bytes()).digest()==digest
                    catalog_published=True
                    host.stdin.write('1\n');host.stdin.flush()
                    continue
                rtl.stdin.write(line);rtl.stdin.flush();reply=rtl.stdout.readline()
                while reply.startswith('WARNING: ') and 'timer.sv:65: value is unhandled for priority or unique case statement' in reply:
                    scope=rtl.stdout.readline()
                    if not scope.strip().startswith('Time:'):raise RuntimeError('unexpected warning details: '+repr(scope))
                    print(reply.strip(),scope.strip(),flush=True)
                    reply=rtl.stdout.readline()
                if not reply.startswith('R '):raise RuntimeError('RTL protocol failed: '+repr(reply))
                host.stdin.write(reply[2:]);host.stdin.flush()
            assert host.wait(timeout=10)==0;rtl.stdin.close();assert rtl.wait(timeout=10)==0
            assert hashlib.sha256(img.read_bytes()).digest()==digest
            assert not args.native_catalog or catalog_published
            print("PASS read-only image SHA256 unchanged")
        finally:
            for proc in (rtl,host):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()

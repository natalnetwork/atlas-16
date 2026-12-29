#!/usr/bin/env python3
"""Build a deterministic Hack/Hack+ guest bootstrap using the project assembler."""
from pathlib import Path
import argparse, sys, json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Software/tools"))
from hackasm import first_pass, second_pass

# Original fixed-width, 5x7 pixel shapes. LSB is leftmost screen pixel.
GLYPHS = {
    "A": ("01110","10001","10001","11111","10001","10001","10001"),
    "T": ("11111","00100","00100","00100","00100","00100","00100"),
    "L": ("10000","10000","10000","10000","10000","10000","11111"),
    "S": ("01111","10000","10000","01110","00001","00001","11110"),
    "1": ("00100","01100","00100","00100","00100","00100","01110"),
    "6": ("01110","10000","10000","11110","10001","10001","01110"),
}

def expected_screen():
    words = [0] * 8192
    for char_index, char in enumerate("ATLAS16"):
        for y, row in enumerate(GLYPHS[char]):
            for x, bit in enumerate(row):
                if bit == "1":
                    for sy in range(2):
                        for sx in range(2):
                            px, py = 16 + 12*char_index + 2*x + sx, 16 + 2*y + sy
                            words[py*32 + px//16] |= 1 << (px%16)
    return words

def literal(value):
    return [f"@{value}", "D=A"] if value < 32768 else [f"@{65535-value}", "D=!A"]

def compact_banner_asm(words):
    """Cold-start-only offset/value table. Same checked writes and order."""
    fields=[];count=0
    for offset,value in enumerate(words):
        if not value:continue
        if offset>=4096:raise ValueError("banner must fit in bank 0")
        fields.extend((offset,value));count+=1
    if not count or len(fields)>224:raise ValueError("banner table exceeds cleared bootstrap workspace")
    groups={}
    for addr,value in enumerate(fields,32):groups.setdefault(value,[]).append(addr)
    commands=["// Cold-start exclusive banner table, no persistent RAM ABI."]
    for value,addresses in groups.items():
        commands.extend(literal(value))
        for addr in addresses:commands.extend((f"@{addr}","M=D"))
    commands.extend(["@32","D=A","@R10","M=D",f"@{count}","D=A","@R14","M=D","(BANNER_TABLE_NEXT)",
                     "@R10","A=M","D=M","@R12","D=D+M","@R13","M=D",
                     "@R10","M=M+1","A=M","D=M","@R11","M=D",
                     "@R13","A=M","M=D","D=M","@R11","D=D-M","@BANNER_TABLE_FAIL","D;JNE",
                     "@R10","M=M+1","@R14","MD=M-1","@BANNER_TABLE_NEXT","D;JGT",
                     "@BANNER_TABLE_CLEAR","0;JMP","(BANNER_TABLE_FAIL)","@R14","M=1",
                     # Table lives in already-cleared cold workspace only.
                     # Restore it to zero on success or banner readback fault.
                     "(BANNER_TABLE_CLEAR)","@32","D=A","@R10","M=D","(BANNER_TABLE_ZERO)",
                     "@R10","A=M","M=0","@R10","MD=M+1",f"@{32+len(fields)}","D=D-A","@BANNER_TABLE_ZERO","D;JLT",
                     "@R10","M=0","@R11","M=0","@R14","D=M","M=0","@FAIL","D;JNE"])
    return commands

def build_boot(output, services=False, storage=False, filesystem=False, directory=False, lookup=False, file_read=False, console=False, shell=False, shell_fs=False, shell_dir=False, program=False, shell_run=False, api=False, text854=False, display720=False, graphics_api=False, desktop_font=None, desktop_pointer=False, desktop_cursor=False, desktop_compact=False, cursor_compact=False, scene_compact=False, shell_compact=False, sound_test=False, monitor=False, monitor_symbols=False, monitor_import=False, app_text=False, app_gui=False, native_basic=False, banner_compact=False, scene_table=False, match_compact=False, shell_packed_responses=None, scene_text_runs=None, shared_hex=None, native_editor_services=False,native_basic_division=False,shell_key_match=False,native_basic_compact=False,native_editor_open=False,native_basic_unpack_safe=False,rom_tail_merge=False,native_basic_for=False,native_basic_text=False,native_writer=False,desktop_launcher_history=False,source_only=False,fast_glyph=False,native_basic_arrays=False,native_basic_strings=False,native_basic_slices=False,native_basic_string_compare=False,native_basic_input=False,native_basic_input_prompt=False,native_basic_mod=False,native_basic_string_input=False,native_basic_val=False,native_basic_str=False,native_basic_concat=False,native_basic_chr=False,native_dir_glob=False):
    if desktop_launcher_history and not (source_only and native_writer and desktop_cursor and app_gui):raise ValueError("launcher/history is opt-in banked source only")
    if native_writer and not native_editor_open:raise ValueError("Writer requires native OPEN")
    if native_basic_chr and not native_basic_concat:raise ValueError("CHR$ requires concat candidate")
    if native_basic_concat and not native_basic_str:raise ValueError("concat requires STR$ candidate")
    if native_basic_str and not native_basic_val:raise ValueError("STR$ requires VAL candidate")
    if native_basic_val and not native_basic_string_input:raise ValueError("VAL requires string INPUT candidate")
    if native_basic_string_input and not native_basic_mod:raise ValueError("string INPUT requires MOD candidate")
    if native_basic_mod and not native_basic_input_prompt:raise ValueError("MOD requires literal INPUT candidate")
    if native_basic_input_prompt and not native_basic_input:raise ValueError("literal INPUT prompt requires INPUT candidate")
    if native_basic_input and not native_basic_string_compare:raise ValueError("interactive input requires string comparison candidate")
    if native_basic_string_compare and not native_basic_slices:raise ValueError("string relations require slice candidate")
    if native_basic_slices and not native_basic_strings:raise ValueError("slices require immutable string candidate")
    if native_basic_strings and not native_basic_arrays:raise ValueError("string variables require banked array profile")
    if native_basic_arrays and not (source_only and desktop_launcher_history and native_basic_text and native_basic_for):raise ValueError("array extension requires opt-in banked full BASIC source")
    if native_basic_text and not native_basic:raise ValueError("literal PRINT requires native BASIC")
    if native_basic_for and not (native_basic and native_basic_compact):raise ValueError("counted FOR requires compact native BASIC")
    if rom_tail_merge and not native_editor_services:raise ValueError("tail merge requires native editor union profile")
    if native_basic_unpack_safe and not native_basic:raise ValueError("safe unpack requires native BASIC")
    if native_editor_open:native_basic_unpack_safe=True
    if native_editor_open and not native_editor_services:raise ValueError("OPEN requires native editor services")
    if native_basic_compact and not native_basic:raise ValueError("compact BASIC classifier requires native BASIC")
    if native_basic_division and not native_basic:raise ValueError("division requires native BASIC")
    if native_editor_services and not (native_basic and app_gui):raise ValueError("resident editor service candidate requires complete BASIC/GUI profile")
    if scene_text_runs is None:scene_text_runs=bool(native_basic and app_gui)
    if scene_text_runs:scene_table=True
    if shared_hex is None:shared_hex=bool(native_basic and app_gui)
    if shell_packed_responses is None:shell_packed_responses=bool(native_basic and app_gui)
    if shell_packed_responses:shell_compact=True
    if native_basic:
        if app_gui:banner_compact=True;scene_table=True;match_compact=True
        display720=True;shell_compact=True
    if app_gui:
        if desktop_font is None or not desktop_pointer:raise ValueError('native app GUI requires desktop font and pointer')
        app_text=True
    if app_text:display720=True
    if monitor_import:monitor_symbols=True
    if monitor_symbols:monitor=True
    if monitor:text854=True
    if sound_test:graphics_api=True
    if scene_table and desktop_font is None:raise ValueError("scene table requires --desktop-font")
    if scene_compact and desktop_font is None:raise ValueError('compact scene requires --desktop-font')
    if desktop_compact and desktop_font is None:raise ValueError("compact desktop requires --desktop-font")
    if cursor_compact and not desktop_cursor:raise ValueError('compact cursor requires --desktop-cursor')
    if desktop_cursor and not desktop_pointer:raise ValueError("native cursor requires --desktop-pointer")
    if desktop_pointer and desktop_font is None:raise ValueError("native desktop pointer requires --desktop-font")
    if desktop_font is not None:graphics_api=True
    if graphics_api:display720=True
    if display720:text854=True
    if text854:shell_run=True;api=True
    program = program or shell_run or api
    shell_dir = shell_dir or program
    shell_fs = shell_fs or shell_dir
    shell = shell or shell_fs
    console = console or shell
    file_read = file_read or console
    lookup = lookup or file_read
    directory = directory or lookup
    filesystem = filesystem or directory
    storage = storage or filesystem
    services = services or storage
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    words = expected_screen()
    commands = []
    for offset, value in enumerate(words):
        if not value:
            continue
        if offset >= 4096:
            raise ValueError("banner must fit in bank 0")
        # Save expected word in R11 and indirect destination in R13.
        commands.extend([f"@{offset}", "D=A", "@R12", "D=D+M", "@R13", "M=D",
                         *literal(value), "@R11", "M=D", "@R13", "A=M", "M=D",
                         "D=M", "@R11", "D=D-M", "@FAIL", "D;JNE"])
    commands += ["@R11", "M=0"]
    if banner_compact:commands=compact_banner_asm(words)
    source = (ROOT / "Software/os/boot.asm.in").read_text().replace("{{BANNER_ASM}}", "\n".join(commands))
    if graphics_api:
        source=source.replace("(BANNER)\n","(BANNER)\n@GFX_BOOT_DONE\nD=A\n@13745\nM=D\n@GFX_NATIVE_INIT\n0;JMP\n(GFX_BOOT_DONE)\n",1)
    if desktop_font is not None:
        source=source.replace("(GFX_BOOT_DONE)\n","(GFX_BOOT_DONE)\n@14051\nM=0\n",1)
        if desktop_pointer:
            source=source.replace("(GFX_BOOT_DONE)\n","(GFX_BOOT_DONE)\n@14084\nM=0\n@14082\nM=0\n@14083\nM=0\n@DESKTOP_POINTER_BOOT_READY\nD=A\n@14070\nM=D\n@GFX_DESKTOP_INPUT_INIT\n0;JMP\n(DESKTOP_POINTER_BOOT_READY)\n",1)
    if desktop_cursor:
        source=source.replace("(DESKTOP_POINTER_BOOT_READY)\n","(DESKTOP_POINTER_BOOT_READY)\n@14088\nM=0\n@14091\nM=0\n",1)
    source = source.replace("{{AFTER_READY}}", "@KERNEL_START\n0;JMP" if services else "")
    source = source.replace("{{SERVICES_ASM}}", (ROOT / "Software/os/services.asm").read_text() if services else "")
    source = source.replace("{{SERVICE_NEXT}}", "SECTOR_STEP" if storage else "KEY_POLL")
    if storage:
        source += "\n" + (ROOT / "Software/os/storage.asm").read_text()
    source = source.replace("{{STORAGE_NEXT}}", "FS_STEP" if filesystem else "KEY_POLL")
    if filesystem:
        source += "\n" + (ROOT / "Software/os/filesystem.asm").read_text()
    directory_dispatch = "@44\nD=M\n@7\nD=D-A\n@DIR_WAIT\nD;JEQ\n@44\nD=M\n@1\nD=D-A\n@FS_WAIT\nD;JEQ"
    if file_read:
        directory_dispatch += "\n@44\nD=M\n@11\nD=D-A\n@FILE_READ_WAIT\nD;JEQ"
    # Sample command exactly once per inactive iteration. If no command,
    # return immediately rather than rereading later: a newly posted
    # command must be handled by the next complete dispatch, never a
    # partially traversed fallback. RAM91 is private dispatch scratch.
    directory_dispatch += "\n@43\nD=M\n@KEY_POLL\nD;JEQ\n@91\nM=D"
    if file_read:
        directory_dispatch += "\n@4\nD=D-A\n@FILE_READ_BEGIN\nD;JEQ\n@131\nM=0"
    if lookup:
        directory_dispatch += "\n" + "\n".join(f"@{i}\nM=0" for i in range(110,115))
    directory_dispatch += "\n@91\nD=M\n@2\nD=D-A\n@DIR_BEGIN\nD;JEQ"
    if lookup:
        directory_dispatch += "\n@91\nD=M\n@3\nD=D-A\n@LOOKUP_BEGIN\nD;JEQ"
    directory_dispatch += "\n@91\nD=M\n@FS_HEADER_BEGIN\n0;JMP"
    source = source.replace("{{DIRECTORY_DISPATCH}}", directory_dispatch if directory else "")
    if directory:
        source += "\n" + (ROOT / "Software/os/fs_directory.asm").read_text()
        # The optional lookup augments one directory scan. The default
        # directory profile expands to precisely the previous machine code.
        hooks = {
            "LOOKUP_RESET":"@92\nM=0",
            "LOOKUP_ENTRY":"@108\nM=0\n@92\nD=M\n@L_ENTRY_DONE\nD;JEQ\n@78\nD=M\n@123\nD=D-M\n@L_ENTRY_DONE\nD;JNE\n@108\nM=1\n(L_ENTRY_DONE)",
            "LOOKUP_COMPARE":"@108\nD=M\n@L_COMPARE_DONE\nD;JEQ\n@87\nD=M\n@115\nA=D+A\nD=M\n@79\nD=D-M\n@L_COMPARE_DONE\nD;JEQ\n@108\nM=0\n(L_COMPARE_DONE)",
            "LOOKUP_CAPTURE":"@108\nD=M\n@L_CAPTURE_DONE\nD;JEQ\n@102\nM=1\n" + "\n".join(f"@86\nD=M\n@{offset}\nA=D+A\nD=M\n@{dest}\nM=D" for offset,dest in zip(range(10,15),range(103,108))) + "\n(L_CAPTURE_DONE)",
            "LOOKUP_FINAL":"@92\nD=M\n@LOOKUP_RESULT\nD;JNE",
            "LOOKUP_CLEAR_RESULTS":"\n".join(f"@{i}\nM=0" for i in range(110,115)) + ("\n@131\nM=0" if file_read else ""),
        }
        for marker,code in hooks.items():
            source=source.replace("{{"+marker+"}}",code if lookup else "")
        cache_hooks={
            "DIR_CACHE_INIT":"@6912\nD=A\n@244\nM=D\n@245\nM=0",
            "DIR_CACHE_ENTRY":"@245\nD=M\n@256\nD=D-A\n@DIR_INVALID\nD;JGE\n@86\nD=M+1\n@58\nM=D\n@9\nD=A\n@87\nM=D\n(DIR_CACHE_LOOP)\n@58\nA=M\nD=M\n@244\nA=M\nM=D\n@58\nM=M+1\n@244\nM=M+1\n@87\nMD=M-1\n@DIR_CACHE_LOOP\nD;JGT\n@245\nM=M+1",
            "DIR_CACHE_VERIFY":"@245\nD=M\n@47\nD=D-M\n@DIR_INVALID\nD;JNE",
            "DIR_CACHE_FAIL":"@245\nM=0",
        }
        for marker,code in cache_hooks.items():
            source=source.replace("{{"+marker+"}}",code if shell_dir else "")
    if lookup:
        source += "\n" + (ROOT / "Software/os/fs_lookup.asm").read_text()
    source = source.replace("{{LOOKUP_STATUS_MAX_DELTA}}", "5" if file_read else "2")
    if file_read:
        source += "\n" + (ROOT / "Software/os/fs_file_read.asm").read_text()
    if console:
        from atlas_console_font import font_words
        # The guest foreground scheduler enters console service after
        # each HAL/filesystem step; renderer returns to keyboard poll.
        source = source.replace("@KEY_POLL\n", "@CONSOLE_STEP\n")
        font_init = []
        for address,word in enumerate(font_words(),6144):
            font_init.extend([f"@{address}","M=0"] if word == 0 else
                             [f"@{word}","D=A",f"@{address}","M=D"])
        prompt_init = []
        for i,ch in enumerate("ATLAS16\nATLAS> " if text854 else "ATLAS> "):
            label=f"CONSOLE_PROMPT_{i}"
            prompt_init.extend([f"@{ord(ch)}","D=A","@145","M=D",f"@{label}","D=A","@152","M=D","@CONSOLE_PUT","0;JMP",f"({label})"])
        console_source=(ROOT / ("Software/os/console_text854.asm" if text854 else "Software/os/console.asm")).read_text()
        console_source=console_source.replace("{{FONT_INIT}}","\n".join(font_init)).replace("{{PROMPT_INIT}}","\n".join(prompt_init))
        if native_basic_input:
            if not text854:raise ValueError("interactive BASIC requires native text console")
            from atlas_basic_input import enable_input_console
            console_source=enable_input_console(console_source)
        if shell:
            console_source=console_source.replace("@KEY_POLL\n","@SHELL_STEP\n")
        source += "\n"+console_source
        if text854:source += "\n"+(ROOT/"Software/os/text854.asm").read_text()
    if shell:
        matcher=[]
        if match_compact:
            # Fold a private bounded copy once. Original shell text remains
            # untouched for filenames and monitor operands.
            matcher += """@157 D=M @24 D=D-A @SHELL_TOO_LONG D;JGT
@185 M=0 @4708 D=A @159 M=D
(SHELL_FOLD_NEXT) @185 D=M @157 D=D-M @SHELL_FOLD_DONE D;JEQ
@185 D=M @160 A=D+A D=M @186 M=D
@97 D=D-A @SHELL_FOLD_KEEP D;JLT @25 D=D-A @SHELL_FOLD_KEEP D;JGT
@186 D=M @32 D=D-A @SHELL_FOLD_STORE 0;JMP
(SHELL_FOLD_KEEP) @186 D=M
(SHELL_FOLD_STORE) @159 A=M M=D @159 M=M+1 @185 M=M+1 @SHELL_FOLD_NEXT 0;JMP
(SHELL_FOLD_DONE)""".split()
        commands=(("HELP","VERSION","MOUNT","DIR","MORE") if shell_dir else ("HELP","VERSION","MOUNT") if shell_fs else ("HELP","VERSION"))
        mode_commands=(("MODE","MODE"),("MODE TEXT","MODE_TEXT"),("MODE GRAPHICS","MODE_GRAPHICS")) if display720 else ()
        if desktop_font is not None:mode_commands+=(("DESKTOP","DESKTOP"),)
        if sound_test:mode_commands+=(("BEEP","BEEP"),)
        for command,label in tuple((c,c) for c in commands)+mode_commands:
            fail=f"SHELL_NOT_{label}"
            matcher += ["@157","D=M",f"@{len(command)}","D=D-A",f"@{fail}","D;JLT" if native_dir_glob and command=="DIR" else "D;JNE"]
            for i,ch in enumerate(command):
                ok=f"SHELL_{label}_CHAR_{i}"
                if match_compact:
                    matcher += [f"@{4708+i}","D=M",f"@{ord(ch)}","D=D-A",f"@{fail}","D;JNE"]
                else:
                    matcher += [f"@{160+i}","D=M",f"@{ord(ch)}","D=D-A",f"@{ok}","D;JEQ",
                                f"@{160+i}","D=M",f"@{ord(ch.lower())}","D=D-A",f"@{fail}","D;JNE",f"({ok})"]
            matcher += [f"@SHELL_{label}","0;JMP",f"({fail})"]
        if shell_fs:
            verbs=(("TYPE","RUNGUI","RUN","FONT","BASIC") if app_gui and native_basic else ("TYPE","RUNGUI","RUN","FONT") if app_gui else ("TYPE","RUN","BASIC") if native_basic else ("TYPE","RUN") if shell_run else ("TYPE",))
            if native_editor_services:verbs+=("SETUP","NEW",)
            if native_editor_open:verbs+=("OPEN",)
            if native_writer:verbs+=("WOPEN",)
            for verb in verbs:
                n=len(verb)
                matcher += ["@157","D=M",f"@{n}","D=D-A",f"@SHELL_NOT_{verb}","D;JLT"]
                for i,ch in enumerate(verb):
                    ok=f"SHELL_{verb}_CHAR_{i}"
                    if match_compact:
                        matcher += [f"@{4708+i}","D=M",f"@{ord(ch)}","D=D-A",f"@SHELL_NOT_{verb}","D;JNE"]
                    else:
                        matcher += [f"@{160+i}","D=M",f"@{ord(ch)}","D=D-A",f"@{ok}","D;JEQ",
                                    f"@{160+i}","D=M",f"@{ord(ch.lower())}","D=D-A",f"@SHELL_NOT_{verb}","D;JNE",f"({ok})"]
                matcher += ["@157","D=M",f"@{n+1}","D=D-A",f"@SHELL_{verb}_USAGE","D;JLE",
                            "@157","D=M",f"@{n+17}","D=D-A",f"@SHELL_{verb}_USAGE","D;JGT",
                            f"@{160+n}","D=M","@32","D=D-A",f"@SHELL_{verb}_USAGE","D;JNE",
                            f"@SHELL_{verb}","0;JMP",f"(SHELL_NOT_{verb})"]
        if monitor:
            from atlas_monitor_asm import monitor_asm,monitor_matchers,monitor_shell_asm
            matcher += monitor_matchers(monitor_symbols,monitor_import,folded_base=4708 if match_compact else None)
        if shell_key_match:
            if not match_compact:raise ValueError("packed key matcher requires folded shell input")
            from atlas_shell_key_match import compact_matchers
            matcher=compact_matchers(matcher)
        queue_limit=41 if shell_run else 40 if shell_fs else 32
        def responses(entries):
            result=[]
            for name,outcome,message in entries:
                response="\n"+(message+"\n" if message else "")+"ATLAS> "
                if len(response)>=queue_limit:raise ValueError("shell response exceeds queue")
                result += [f"(SHELL_{name})",f"@{outcome}","D=A","@188","M=D"]
                # Pack three characters per positive 15-bit ROM literal.
                # A..Z map to 1..26; zero padding/terminator is reserved.
                # Any other character (e.g. the version number) takes the
                # existing exact literal path. Short responses use grouping.
                alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ -/.:"
                codes={c:i+1 for i,c in enumerate(alphabet)}
                count=(len(message)+2)//3
                old_cost=2*len(message)+2*len(set(message))+6
                packed_cost=4*count+12
                if shell_packed_responses and message and all(c in codes for c in message) and packed_cost<old_cost:
                    # Packed input lives in the tail of the *same* eventual
                    # payload. For L chars, C=ceil(L/3), and packet k<C:
                    # 3*k <= L-C+k; forward expansion never overwrites an
                    # unread packed word. The sentinel at 193+L is replaced
                    # by the normal shared LF/prompt, with no trailing writes.
                    base=193+len(message)-count
                    for i in range(count):
                        chunk=message[3*i:3*i+3]
                        word=sum(codes[c]<<(10-5*j) for j,c in enumerate(chunk))
                        result += [f"@{word}","D=A",f"@{base+i}","M=D"]
                    result += [f"@{193+len(message)}","M=0",f"@{base}","D=A","@158","M=D",
                               "@193","D=A","@159","M=D","@SHELL_PACKED_NEXT","0;JMP"]
                elif shell_compact:
                    # Only the message payload varies. Queue positions are
                    # fixed RAM words, so share repeated character literals.
                    # Scratch 159 is the existing queue cursor, reset by
                    # SHELL_START_OUTPUT before the foreground scheduler runs.
                    groups={}
                    for j,ch in enumerate(message):groups.setdefault(ord(ch),[]).append(193+j)
                    for ch,addresses in groups.items():
                        result += [f"@{ch}","D=A"]
                        for addr in addresses:result += [f"@{addr}","M=D"]
                    result += [f"@{193+len(message)}","D=A","@159","M=D","@SHELL_SHARED_PROMPT","0;JMP"]
                else:
                    for j,ch in enumerate(response):
                        result += [f"@{ord(ch)}","D=A",f"@{192+j}","M=D"]
                    result += [f"@{192+len(response)}","M=0","@SHELL_START_OUTPUT","0;JMP"]
            return "\n".join(result)
        response_code=responses((("HELP",1,"MOUNT DIR RUN RUNGUI BASIC FONT" if native_basic and app_gui else "MOUNT DIR TYPE RUN BASIC MODE" if native_basic else "MOUNT DIR RUN RUNGUI FONT MODE" if app_gui else "MOUNT DIR TYPE RUN MODE DESKTOP" if desktop_font is not None else "MOUNT TYPE DIR MORE RUN MODE" if display720 else "VERSION MOUNT TYPE DIR MORE RUN" if shell_run else "VERSION MOUNT TYPE DIR MORE" if shell_dir else "HELP VERSION MOUNT TYPE" if shell_fs else "HELP VERSION"),("VERSION",2,"ATLAS OS 0.1"),
            ("UNKNOWN",3,"UNKNOWN COMMAND"),("TOO_LONG",4,"LINE TOO LONG"),("EMPTY",5,"")))
        fs_dispatch=[]
        if shell_fs:
            for state,label in ((3,"SHELL_MOUNT_HEADER"),(4,"SHELL_MOUNT_DIRECTORY"),(5,"SHELL_TYPE_LOOKUP"),(6,"SHELL_TYPE_READ"),(7,"SHELL_STREAM")):
                fs_dispatch += ["@155","D=M",f"@{state}","D=D-A",f"@{label}","D;JEQ"]
            if shell_dir:
                fs_dispatch += ["@155","D=M","@8","D=D-A","@SHELL_DIR_STREAM","D;JEQ"]
        if shell_run:
            fs_dispatch += ["@155","D=M","@9","D=D-A","@SHELL_RUN_STREAM","D;JEQ"]
        if display720:
            fs_dispatch += ["@155","D=M","@10","D=D-A","@SHELL_MODE_WAIT","D;JEQ"]
            response_code += "\n"+responses((("MODE_TEXT_OK",40,"MODE TEXT"),("MODE_GRAPHICS_OK",41,"MODE GRAPHICS"),
                ("MODE_UNSUPPORTED",42,"MODE UNSUPPORTED"),("MODE_BUSY",43,"MODE BUSY"),("MODE_ERROR",44,"MODE ERROR"),("MODE_TIMEOUT",45,"MODE TIMEOUT")))
        if desktop_font is not None:
            response_code=response_code.replace("(SHELL_MODE_TEXT_OK)\n","(SHELL_MODE_TEXT_OK)\n@14051\nM=0\n",1)
            response_code += "\n"+responses((("DESKTOP_OK",47,"DESKTOP OK"),("DESKTOP_ERROR",48,"DESKTOP ERROR - ESC")))
            if desktop_pointer:
                response_code=response_code.replace("(SHELL_MODE_TEXT_OK)\n","(SHELL_MODE_TEXT_OK)\n@14084\nM=0\n@DESKTOP_POINTER_TEXT_READY\nD=A\n@14070\nM=D\n@GFX_DESKTOP_INPUT_INIT\n0;JMP\n(DESKTOP_POINTER_TEXT_READY)\n",1)
        if desktop_cursor:
            response_code=response_code.replace("(DESKTOP_POINTER_TEXT_READY)\n","(DESKTOP_POINTER_TEXT_READY)\n@DESKTOP_CURSOR_TEXT_HIDDEN\nD=A\n@14087\nM=D\n@GFX_CURSOR_HIDE\n0;JMP\n(DESKTOP_CURSOR_TEXT_HIDDEN)\n",1)
        if app_text:
            for state,label in ((13,"SHELL_APP_RENDER"),(14,"SHELL_APP_KEY"),(15,"KEY_POLL")):
                fs_dispatch += ["@155","D=M",f"@{state}","D=D-A",f"@{label}","D;JEQ"]
            response_code += "\n"+responses((("APP_ERROR",68,"APP ERROR"),("APP_DONE",69,"APP CLOSED")))
        if app_gui:
            fs_dispatch += ["@155","D=M","@16","D=D-A","@SHELL_APP_MODE_WAIT","D;JEQ"]
            response_code += "\n"+responses((("FONT_OK",70,"FONT LOADED"),("FONT_ERROR",71,"FONT ERROR"),
                ("FONT_REQUIRED",72,"LOAD FONT FIRST"),("FONT_USAGE",11,"FONT NAME"),("RUNGUI_USAGE",11,"RUNGUI NAME")))
        if native_basic:
            fs_dispatch += ["@155","D=M","@17","D=D-A","@SHELL_BASIC_STREAM","D;JEQ"]
            if native_basic_input:fs_dispatch += ["@155","D=M","@19","D=D-A","@SHELL_BASIC_INPUT_STEP","D;JEQ"]
            response_code += "\n"+responses((("BASIC_USAGE_TEXT",11,"BASIC NAME"),("BASIC_MODE",75,"BASIC NEEDS TEXT")))
        if native_editor_services:
            response_code += "\n"+responses((("SETUP_USAGE",11,"SETUP NAME"),("SETUP_OK",76,"SETUP LOADED"),("SETUP_ERROR",77,"SETUP ERROR")))
        if sound_test:
            fs_dispatch += ["@155","D=M","@11","D=D-A","@SHELL_BEEP_WAIT","D;JEQ"]
            response_code += "\n"+responses((("BEEP_OK",49,"SOUND TEST DONE"),("BEEP_BUSY",50,"SOUND BUSY"),("BEEP_TIMEOUT",51,"SOUND TIMEOUT")))
        if monitor:response_code += "\n"+responses((("MON_SYNTAX",54,"MONITOR SYNTAX"),("MON_USAGE",55,"ASM WORD / DISASM HEX"),("MON_MONITOR",55,"ASM/DISASM PUT/LIST LABEL CLR" if monitor_symbols else "ASM/DISASM PUT/LIST LEN CLR"),("MON_CLEARED",58,"MONITOR CLEARED"),("MON_FULL",60,"MONITOR FULL"),("MON_RANGE",61,"MONITOR RANGE")))
        if monitor_symbols:response_code += "\n"+responses((("MON_FORWARD",62,"FORWARD LABEL"),("MON_DEFINED",63,"LABEL DEFINED"),("MON_UNDEFINED",64,"UNDEFINED LABEL"),("MON_UNRESOLVED",65,"UNRESOLVED LABEL"),("MON_DUPLICATE",66,"DUPLICATE LABEL"),("MON_SYMFULL",67,"SYMBOL TABLE FULL")))
        shell_source=(ROOT/"Software/os/shell.asm").read_text()
        if app_gui:shell_source=shell_source.replace("(SHELL_INIT)\n","(SHELL_INIT)\n@3000\nM=0\n@3001\nM=0\n",1)
        if native_editor_services:shell_source=shell_source.replace("(SHELL_INIT)\n","(SHELL_INIT)\n@9668\nM=0\n@9678\nM=0\n@9698\nM=0\n@9905\nM=0\n@9909\nM=0\n@9912\nM=0\n",1)
        if monitor_symbols:shell_source=shell_source.replace("(SHELL_INIT)\n","(SHELL_INIT)\n@14143\nM=0\n",1)
        if monitor:shell_source=shell_source.replace("(SHELL_INIT)\n","(SHELL_INIT)\n@14140\nM=0\n@14141\nM=0\n",1)
        if desktop_font is not None:
            old="@24\nD=M\n@156\nM=D\n// HPS input daemon"
            if shell_source.count(old)!=1:raise ValueError("desktop keyboard anchor drift")
            shell_source=shell_source.replace(old,"@24\nD=M\n@156\nM=D\n@14051\nD=M\n@SHELL_DESKTOP_KEY\nD;JNE\n// HPS input daemon",1)
            if desktop_pointer:
                old="D;JNE\n@24\nD=M\n@156\nD=D-M\n@KEY_POLL"
                if shell_source.count(old)!=1:raise ValueError("pointer polling anchor drift")
                shell_source=shell_source.replace(old,"D;JNE\n@14051\nD=M\n@SHELL_DESKTOP_POINTER_POLL\nD;JNE\n@24\nD=M\n@156\nD=D-M\n@KEY_POLL",1)
        shell_source=shell_source.replace("{{SHELL_MATCHERS}}","\n".join(matcher)).replace("{{SHELL_RESPONSES}}",response_code)
        shell_source=shell_source.replace("{{SHELL_FS_DISPATCH}}","\n".join(fs_dispatch)).replace("{{SHELL_QUEUE_LIMIT}}",str(queue_limit))
        source += "\n"+shell_source
        if shell_compact:
            # All static responses start with LF. Nonempty payload gets its
            # own LF before the common prompt. No dynamic source or pointer
            # derived from untrusted input: only build-time queue lengths.
            prompt=["(SHELL_SHARED_PROMPT)","@10","D=A","@192","M=D",
                    "@159","D=M","@193","D=D-A","@SHELL_SHARED_PROMPT_CHARS","D;JEQ",
                    "@10","D=A","@159","A=M","M=D","@159","M=M+1","(SHELL_SHARED_PROMPT_CHARS)"]
            for ch in "ATLAS> ":prompt += [f"@{ord(ch)}","D=A","@159","A=M","M=D","@159","M=M+1"]
            prompt += ["@159","A=M","M=0","@SHELL_START_OUTPUT","0;JMP"]
            source += "\n"+"\n".join(prompt)
            if shell_packed_responses:
                # The foreground output path already clears RAM157..159
                # before polling. RAM192 is republished as LF by the shared
                # prompt. Leave every other RAM word and trailing queue cell
                # exactly as the literal response implementation does.
                decode=["(SHELL_PACKED_NEXT)","@158","A=M","D=M","@SHELL_SHARED_PROMPT","D;JEQ",
                        "@157","M=D","@158","M=M+1","(SHELL_PACKED_CHAR)","@157","D=M","@SHELL_PACKED_NEXT","D;JEQ","@192","M=0"]
                for i in range(5):
                    skip=f"SHELL_PACKED_BIT_{i}"
                    decode += [f"@{1<<(10+i)}","D=A","@157","D=D&M",f"@{skip}","D;JEQ",f"@{1<<i}","D=A","@192","M=D+M",f"({skip})"]
                decode += ["@192","D=M","@27","D=D-A","@SHELL_PACKED_ALPHA","D;JLT"]
                symbols=" -/.:"
                for i,c in enumerate(symbols):
                    hit=f"SHELL_PACKED_PUNCT_{i}"
                    if i:decode += ["@1","D=D-A"]
                    decode += [f"@{hit}","D;JEQ"]
                # All packed words are ROM literals and the packet expansion
                # has no arbitrary-address writes; this path is unreachable.
                decode += ["@SHELL_SHARED_PROMPT","0;JMP",
                           "(SHELL_PACKED_ALPHA)","@192","D=M","@64","D=D+A","@SHELL_PACKED_EMIT","0;JMP"]
                for i,c in enumerate(symbols):
                    decode += [f"(SHELL_PACKED_PUNCT_{i})",f"@{ord(c)}","D=A","@SHELL_PACKED_EMIT","0;JMP"]
                decode += ["(SHELL_PACKED_EMIT)","@159","A=M","M=D","@159","M=M+1","@157","D=M"]
                for _ in range(5):decode += ["D=D+M","M=D"]
                decode += ["@32767","D=D&A","@157","M=D","@SHELL_PACKED_CHAR","0;JMP"]
                source += "\n"+"\n".join(decode)
        if monitor:source += "\n"+monitor_asm()+monitor_shell_asm(monitor_symbols,monitor_import,shared_hex=shared_hex)
        if monitor_symbols:
            from atlas_monitor_symbol_asm import monitor_symbol_asm
            source += "\n"+monitor_symbol_asm()
        if sound_test:source += "\n"+(ROOT/"Software/os/shell_sound_test.asm").read_text()
        if display720:
            mode_source=(ROOT/"Software/os/shell_mode720.asm").read_text()
            if graphics_api:
                mode_source=mode_source.replace("(SHELL_MODE_GRAPHICS)\n","(SHELL_MODE_GRAPHICS)\n@13747\nD=M\n@SHELL_MODE_ERROR\nD;JNE\n@13722\nD=M\n@SHELL_MODE_ERROR\nD;JLT\n@2\nD=D-A\n@SHELL_MODE_ERROR\nD;JGT\n",1)
            source += "\n"+mode_source
        if shell_fs:
            high=["@242","M=0"]
            for bit in range(8,16):
                done=f"SHELL_FS_HIGH_{bit}"
                high += ([f"@{1<<bit}","D=A"] if bit<15 else ["@32767","D=!A"])
                high += ["@241","D=D&M",f"@{done}","D;JEQ",f"@{1<<(bit-8)}","D=A","@242","M=D+M",f"({done})"]
            filesystem_responses=responses((("MOUNT_OK",6,"MOUNT OK"),("TYPE_DONE",7,""),("STORAGE_UNAVAILABLE",8,"STORAGE UNAVAILABLE"),
                ("NOT_FOUND",9,"NOT FOUND"),("MOUNT_FIRST",10,"MOUNT FIRST"),("INVALID_NAME",11,"INVALID NAME"),
                ("TYPE_USAGE",11,"TYPE NAME"),("FILE_TOO_LARGE",12,"FILE TOO LARGE"),("READ_ERROR",13,"READ ERROR"),
                ("BAD_VOLUME",14,"BAD VOLUME"),("FS_BUSY",15,"STORAGE BUSY")))
            fs_source=(ROOT/"Software/os/shell_fs.asm").read_text()
            fs_source=fs_source.replace("{{SHELL_FS_HIGH_BYTE}}","\n".join(high)).replace("{{SHELL_FS_RESPONSES}}",filesystem_responses)
            fs_source=fs_source.replace("{{SHELL_DIR_MOUNT_RESET}}",("@246\nM=0\n@13995\nM=0\n@13999\nM=0" if native_dir_glob else "@246\nM=0") if shell_dir else "")
            if shell_run:
                # The TYPE and RUN paths share the identical verified lookup/read path.
                fs_source=fs_source.replace("(SHELL_TYPE)\n","(SHELL_TYPE)\n@9664\nM=0\n@5\nD=A\n@9665\nM=D\n(SHELL_FILE_COMMAND)\n")
                fs_source=fs_source.replace("@157\nD=M\n@5\nD=D-A\n@93","@157\nD=M\n@9665\nD=D-M\n@93")
                fs_source=fs_source.replace("@165\nD=A\n@232","@160\nD=A\n@9665\nD=D+M\n@232")
                fs_source=fs_source.replace("// Only status12 permits any read of the staged data.\n","// Only status12 permits any read of the staged data.\n@9664\nD=M\n@SHELL_RUN_START\nD;JNE\n")
            if native_editor_services:
                # The verified file staging overlaps private editor tables;
                # no caller may regard a previously staged profile as live.
                anchor="(SHELL_FILE_COMMAND)\n"
                assert fs_source.count(anchor)==1
                fs_source=fs_source.replace(anchor,anchor+"@9698\nM=0\n@9905\nM=0\n@9909\nM=0\n@9912\nM=0\n",1)
            if native_editor_services:
                from atlas_editor_resident import new_filename_fs
                fs_source=new_filename_fs(fs_source)
                if native_editor_open:
                    from atlas_editor_open import fs_patch
                    fs_source=fs_patch(fs_source)
            source += "\n"+fs_source
        if shell_dir:
            dir_high=["@242","M=0"]
            for bit in range(8,16):
                done=f"SHELL_DIR_HIGH_{bit}"
                dir_high += ([f"@{1<<bit}","D=A"] if bit<15 else ["@32767","D=!A"])
                dir_high += ["@241","D=D&M",f"@{done}","D;JEQ",f"@{1<<(bit-8)}","D=A","@242","M=D+M",f"({done})"]
            dir_responses=responses((("DIR_END",17,"END OF DIRECTORY"),("DIR_EMPTY",18,"EMPTY DIRECTORY")) + ((("DIR_MASK_ERROR",11,"INVALID MASK"),("DIR_NO_MATCH",18,"NO MATCHES")) if native_dir_glob else ()))
            for label,message in (("DIR_PAGE_MORE","MORE\nATLAS> "),("DIR_PAGE_DONE","ATLAS> ")):
                page_code=[f"(SHELL_{label})","@16","D=A","@188","M=D"]
                for j,ch in enumerate(message):
                    page_code += [f"@{ord(ch)}","D=A",f"@{192+j}","M=D"]
                page_code += [f"@{192+len(message)}","M=0","@SHELL_START_OUTPUT","0;JMP"]
                dir_responses += "\n"+"\n".join(page_code)
            dir_source=(ROOT/("Software/os/shell_dir_text854.asm" if text854 else "Software/os/shell_dir.asm")).read_text()
            dir_source=dir_source.replace("{{SHELL_DIR_HIGH_BYTE}}","\n".join(dir_high)).replace("{{SHELL_DIR_RESPONSES}}",dir_responses)
            if native_dir_glob:
                from atlas_dir_glob import patch_dir
                dir_source=patch_dir(dir_source,text854)
            source += "\n"+dir_source
    if shell_run:
        # Success message: native arithmetic converts the returned 16-bit value
        # to four hexadecimal digits (no host formatting).
        run_responses=responses((("RUN_BAD_FORMAT",20,"ATX FORMAT"),("RUN_BAD_STACK",21,"ATX STACK"),
                                 ("RUN_BAD_PC",22,"ATX PC"),("RUN_BAD_BUDGET",23,"ATX BUDGET"),
                                 ("RUN_BAD_OUTPUT",24,"ATX OUTPUT"),("RUN_USAGE_TEXT",11,"RUN NAME")))
        if graphics_api:run_responses += "\n"+responses((("RUN_BAD_GRAPHICS",46,"ATX GFX"),))
        # Begin status on a fresh line after the input or program output.
        success_queue=[]
        for i,ch in enumerate("\nRUN OK 0x0000\nATLAS> "):
            success_queue += [f"@{ord(ch)}","D=A",f"@{192+i}","M=D"]
        success_queue += ["@213","M=0"]
        # In both cases the next prompt starts after the status line.
        digits=[]
        if shared_hex:
            digits += ["@9218","D=M","@157","M=D","@202","D=A","@159","M=D",
                       "@SHELL_HEX_WORD","0;JMP","(SHELL_RUN_HEX_DONE)"]
        else:
            for nib in range(4):
                digits += ["@9667","M=0"]
                for bit in range(4):
                    mask=1<<(4*(3-nib)+bit)
                    skip=f"RUN_DIGIT_{nib}_{bit}"
                    digits += (["@32767","D=!A"] if mask==32768 else [f"@{mask}","D=A"])
                    digits += ["@9218","D=D&M",f"@{skip}","D;JEQ",f"@{1<<bit}","D=A","@9667","M=D+M",f"({skip})"]
                decimal=f"RUN_DIGIT_DECIMAL_{nib}";done=f"RUN_DIGIT_DONE_{nib}"
                digits += ["@9667","D=M","@10","D=D-A",f"@{decimal}","D;JLT","@9667","D=M","@55","D=D+A",f"@{done}","0;JMP",f"({decimal})","@9667","D=M","@48","D=D+A",f"({done})",f"@{202+nib}","M=D"]
        run_source=(ROOT / "Software/os/shell_run.asm").read_text()
        if app_text:
            anchor="(SHELL_RUN_START)\n"
            assert run_source.count(anchor)==1
            dispatch="""@131
D=M
@4
D=D-A
@SHELL_RUN_LEGACY
D;JLT
@4096
D=M
@21569
D=D-A
@SHELL_RUN_LEGACY
D;JNE
@4097
D=M
@13144
D=D-A
@SHELL_RUN_LEGACY
D;JNE
@SHELL_APP_BEGIN
0;JMP
(SHELL_RUN_LEGACY)
"""
            if app_gui:
                dispatch="@9664\nD=M\n@2\nD=D-A\n@SHELL_FONT_READ\nD;JEQ\n"+dispatch
                dispatch=dispatch.replace("(SHELL_RUN_LEGACY)\n","(SHELL_RUN_LEGACY)\n@9664\nD=M\n@3\nD=D-A\n@SHELL_APP_ERROR\nD;JEQ\n",1)
            run_source=run_source.replace(anchor,anchor+dispatch,1)
        if native_basic:
            anchor="(SHELL_RUN_START)\n"
            assert run_source.count(anchor)==1
            run_source=run_source.replace(anchor,anchor+"@9664\nD=M\n@4\nD=D-A\n@SHELL_BASIC_START\nD;JEQ\n",1)
        if native_editor_services:
            anchor="(SHELL_RUN_START)\n"
            assert run_source.count(anchor)==1
            run_source=run_source.replace(anchor,anchor+"@9664\nD=M\n@5\nD=D-A\n@SHELL_SETUP_READ\nD;JEQ\n",1)
            from atlas_editor_resident import new_filename_run
            run_source=new_filename_run(run_source)
            if native_editor_open:
                from atlas_editor_open import run_patch
                run_source=run_patch(run_source)
        if graphics_api:
            old="(SHELL_RUN_RETURN)\n"
            if run_source.count(old)!=1:raise ValueError("graphics shell return anchor drift")
            run_source=run_source.replace(old,old+"@GFX_SHELL_DISPATCH\n0;JMP\n(GFX_SHELL_RESUME)\n@9217\nD=M\n@7\nD=D-A\n@SHELL_RUN_BAD_GRAPHICS\nD;JEQ\n",1)
        source += "\n"+run_source.replace("{{RUN_RESPONSES}}",run_responses).replace("{{RUN_SUCCESS_QUEUE}}","\n".join(success_queue+digits))
        if shared_hex:
            # Both callers own the foreground output queue. Scratch
            # 157..159 is cleared by SHELL_START_OUTPUT as before.
            # Destructively shift a *copy* of the result, never 9218/14110.
            code=["(SHELL_HEX_WORD)","@158","M=0"]
            for i in range(4):
                skip=f"SHELL_HEX_WORD_SKIP_{i}"
                code += (["@32767","D=!A"] if i==3 else [f"@{1<<(12+i)}","D=A"])
                code += ["@157","D=D&M",f"@{skip}","D;JEQ",f"@{1<<i}","D=A","@158","M=D+M",f"({skip})"]
            code += ["@158","D=M","@10","D=D-A","@SHELL_HEX_WORD_DEC","D;JLT",
                     "@158","D=M","@55","D=D+A","@SHELL_HEX_WORD_EMIT","0;JMP",
                     "(SHELL_HEX_WORD_DEC)","@158","D=M","@48","D=D+A",
                     "(SHELL_HEX_WORD_EMIT)","@159","A=M","M=D","@159","M=M+1","@157","D=M"]
            for _ in range(4):code += ["D=D+M","M=D"]
            if monitor:
                code += ["@188","D=M","@19","D=D-A","@SHELL_HEX_WORD_RUN","D;JEQ",
                         "@159","D=M","@199","D=D-A","@SHELL_HEX_WORD","D;JLT","@SHELL_MON_HEX_DONE","0;JMP",
                         "(SHELL_HEX_WORD_RUN)"]
            code += ["@159","D=M","@206","D=D-A","@SHELL_HEX_WORD","D;JLT","@SHELL_RUN_HEX_DONE","0;JMP"]
            source += "\n"+"\n".join(code)
    if program:
        interpreter=(ROOT / "Software/os/atx.asm").read_text()
        if graphics_api:
            from atlas_api_rom import enable_native_graphics_stage,allow_trusted_timer_present
            interpreter=enable_native_graphics_stage(interpreter,(ROOT/"Software/os/atx_graphics_stage.asm").read_text())
            driver=(ROOT/"Software/os/graphics_native_present.asm").read_text()
            source += "\n"+allow_trusted_timer_present(driver)
            for name in ("graphics_native_clip.asm","graphics_native_fill.asm","graphics_native_init.asm","graphics_native_execute.asm","graphics_native_shell.asm"):
                source += "\n"+(ROOT/"Software/os"/name).read_text()
            if desktop_font is not None:
                from atlas_graphics_font import import_font
                from atlas_desktop_demo import scene,draw_asm,render,raster720
                font_pack=import_font(desktop_font,size=14)
                desktop_scene=scene(font_pack,escape=True,launcher=desktop_launcher_history)
                glyph_source=(ROOT/"Software/os/graphics_native_glyph.asm").read_text()
                if fast_glyph:
                    from atlas_glyph_run_merge import enable_vertical_merge
                    glyph_source=enable_vertical_merge(glyph_source)
                source += "\n"+glyph_source
                desktop_source=(ROOT/"Software/os/graphics_desktop_shell.asm").read_text()
                if desktop_pointer:
                    from atlas_desktop_input_asm import input_asm
                    desktop_source=desktop_source.replace("(SHELL_DESKTOP)\n","(SHELL_DESKTOP)\n@14084\nM=0\n",1)
                    old="@14051\nM=1\n@SHELL_DESKTOP_OK"
                    if desktop_source.count(old)!=1:raise ValueError("pointer entry anchor drift")
                    desktop_source=desktop_source.replace(old,"@DESKTOP_POINTER_ENTRY_READY\nD=A\n@14070\nM=D\n@GFX_DESKTOP_INPUT_INIT\n0;JMP\n(DESKTOP_POINTER_ENTRY_READY)\n@14082\nM=0\n@14083\nM=0\n@14084\nM=1\n"+old,1)
                    pointer_shell=(ROOT/"Software/os/desktop_pointer_shell.asm").read_text()
                    if desktop_cursor:
                        from atlas_desktop_cursor_asm import cursor_asm
                        source += "\n"+cursor_asm(compact=cursor_compact)
                        desktop_source=desktop_source.replace("(DESKTOP_POINTER_ENTRY_READY)\n","(DESKTOP_POINTER_ENTRY_READY)\n@DESKTOP_CURSOR_ENTRY_READY\nD=A\n@14087\nM=D\n@GFX_CURSOR_INIT\n0;JMP\n(DESKTOP_CURSOR_ENTRY_READY)\n",1)
                        pointer_shell=pointer_shell.replace("(DESKTOP_POINTER_POLLED)\n","(DESKTOP_POINTER_POLLED)\n@DESKTOP_CURSOR_UPDATED\nD=A\n@14087\nM=D\n@GFX_CURSOR_UPDATE\n0;JMP\n(DESKTOP_CURSOR_UPDATED)\n",1)
                    input_source=input_asm()
                    if app_gui:
                        from atlas_atx3_gui_shell import input_hook
                        input_source=input_hook(input_source)
                    source += "\n"+input_source+"\n"+(ROOT/"Software/os/desktop_mouse_sample.asm").read_text()+"\n"+pointer_shell
                if native_editor_services:
                    desktop_source=desktop_source.replace("(SHELL_DESKTOP)\n","(SHELL_DESKTOP)\n@9698\nM=0\n",1)
                source += "\n"+desktop_source
                source += "\n"+draw_asm(scene(font_pack,escape=True,text_runs=True,launcher=desktop_launcher_history) if scene_text_runs else desktop_scene,compact=desktop_compact,streamline=scene_compact,table=scene_table)
                raster720(render(desktop_scene)).save(output/"Atlas16-Desktop-Shell-Reference-720p.png")
        elif api:
            from atlas_api_rom import enable_api
            interpreter=enable_api(interpreter,(ROOT / "Software/os/atx_api.asm").read_text())
        source += "\n" + interpreter
    if app_text:
        from atlas_atx3_banked import source as app_source
        app_core=app_source()
        if native_editor_services:
            from atlas_editor_resident import editor_vm_patch
            app_core=editor_vm_patch(app_core)
            if native_editor_open:
                from atlas_editor_open import app_core_patch
                app_core=app_core_patch(app_core)
        source += "\n"+app_core
        text_renderer=(ROOT/"Software/os/atx3_text_render.asm").read_text()
        if native_editor_services:
            from atlas_editor_resident import text_color_patch,gui_color_patch,editor_identity_patch
            text_renderer=text_color_patch(text_renderer)
        source += "\n"+text_renderer
        if app_gui:
            from atlas_atx3_gui_shell import source as gui_shell
            for name in ("atx3_gui_font.asm","atx3_gui_render.asm"):
                renderer=(ROOT/"Software/os"/name).read_text()
                if native_editor_services and name=="atx3_gui_render.asm":renderer=gui_color_patch(renderer)
                if native_writer and name=="atx3_gui_render.asm":
                    from atlas_writer_resident import view_patch
                    renderer=view_patch(renderer)
                source += "\n"+renderer
            shell_app=gui_shell(cursor=desktop_cursor)
            if native_editor_services:shell_app=editor_identity_patch(shell_app)
            if native_writer:
                from atlas_writer_resident import identity_patch
                shell_app=identity_patch(shell_app)
            if native_editor_open:
                from atlas_editor_open import app_shell_patch
                shell_app=app_shell_patch(shell_app)
            source += "\n"+shell_app
        else:source += "\n"+(ROOT/"Software/os/shell_atx3_text.asm").read_text()
    if native_basic:
        for name in ("shell_native_basic.asm","native_basic_control.asm","native_basic_condition.asm","native_basic_line.asm","native_basic_expr.asm"):
            basic_source=(ROOT/"Software/os"/name).read_text()
            if native_basic_unpack_safe and name=="shell_native_basic.asm":
                from atlas_basic_unpack_safe import safe_unpack
                basic_source=safe_unpack(basic_source)
            if native_editor_open and name=="shell_native_basic.asm":
                from atlas_editor_open import basic_patch
                basic_source=basic_patch(basic_source)
            if native_basic_compact and name=="native_basic_control.asm":
                from atlas_basic_control_compact import compact_control
                basic_source=compact_control(basic_source,for_loop=native_basic_for)
                if native_basic_for:
                    from atlas_basic_for import enable_for
                    basic_source=enable_for(basic_source)
            if native_basic_division and name=="native_basic_expr.asm":
                from atlas_basic_division import enable_division
                basic_source=enable_division(basic_source)
            if native_basic_text:
                from atlas_basic_print_text import enable_text_control,enable_text_line,enable_text_shell
                if name=="shell_native_basic.asm":basic_source=enable_text_shell(basic_source)
                if name=="native_basic_control.asm":basic_source=enable_text_control(basic_source)
                if name=="native_basic_line.asm":basic_source=enable_text_line(basic_source)
            if native_basic_arrays:
                from atlas_basic_arrays import enable_arrays_control,enable_arrays_expr,enable_arrays_line
                basic_source={"native_basic_control.asm":enable_arrays_control,"native_basic_line.asm":enable_arrays_line,"native_basic_expr.asm":enable_arrays_expr}.get(name,lambda x:x)(basic_source)
            if native_basic_strings:
                from atlas_basic_strings import enable_strings_control,enable_strings_expr,enable_strings_line
                basic_source={"native_basic_control.asm":enable_strings_control,"native_basic_line.asm":enable_strings_line,"native_basic_expr.asm":enable_strings_expr}.get(name,lambda x:x)(basic_source)
            if native_basic_slices:
                from atlas_basic_slices import enable_slices_expr,enable_slices_line
                basic_source={"native_basic_line.asm":enable_slices_line,"native_basic_expr.asm":enable_slices_expr}.get(name,lambda x:x)(basic_source)
            if native_basic_string_compare and name=="native_basic_condition.asm":
                from atlas_basic_string_compare import enable_string_compare
                basic_source=enable_string_compare(basic_source)
            if native_basic_input:
                from atlas_basic_input import enable_input_line,enable_input_control,append_input_decimal,enable_input_shell
                basic_source={"shell_native_basic.asm":enable_input_shell,"native_basic_control.asm":lambda x:append_input_decimal(enable_input_control(x)),"native_basic_line.asm":enable_input_line}.get(name,lambda x:x)(basic_source)
            if native_basic_input_prompt:
                from atlas_basic_input_prompt import enable_prompt_line,enable_prompt_control,enable_prompt_shell
                basic_source={"shell_native_basic.asm":enable_prompt_shell,"native_basic_control.asm":enable_prompt_control,"native_basic_line.asm":enable_prompt_line}.get(name,lambda x:x)(basic_source)
            if native_basic_mod and name=="native_basic_expr.asm":
                from atlas_basic_mod import enable_mod
                basic_source=enable_mod(basic_source)
            if native_basic_string_input:
                from atlas_basic_string_input import enable_string_input_line,enable_string_input_expr,enable_string_input_compare,enable_string_input_control,enable_string_input_shell
                basic_source={"shell_native_basic.asm":enable_string_input_shell,"native_basic_control.asm":enable_string_input_control,"native_basic_line.asm":enable_string_input_line,"native_basic_expr.asm":enable_string_input_expr,"native_basic_condition.asm":enable_string_input_compare}.get(name,lambda x:x)(basic_source)
            if native_basic_val and name=="native_basic_expr.asm":
                from atlas_basic_val import enable_val
                basic_source=enable_val(basic_source)
            if native_basic_str and name=="native_basic_line.asm":
                from atlas_basic_str import enable_str
                basic_source=enable_str(basic_source)
            if native_basic_concat:
                from atlas_basic_concat import enable_concat_line,enable_concat_compare
                basic_source={"native_basic_line.asm":enable_concat_line,"native_basic_condition.asm":enable_concat_compare}.get(name,lambda x:x)(basic_source)
            if native_basic_chr and name=="native_basic_line.asm":
                from atlas_basic_chr import enable_chr
                basic_source=enable_chr(basic_source)
            source += "\n"+basic_source
    if native_editor_services:
        from atlas_editor_resident import resident_source,setup_shell_source,editor_renderer_source,editor_plan_source,new_filename_source
        render=editor_renderer_source();plan=editor_plan_source();filename=new_filename_source()
        if native_writer:
            from atlas_writer_resident import lex_patch,plan_patch,filename_patch
            render=lex_patch(render);plan=plan_patch(plan);filename=filename_patch(filename)
        source += "\n"+resident_source()+setup_shell_source()+render+plan+filename
        if native_editor_open:
            from atlas_editor_open import source as open_source,clear_seed_patch
            opened=open_source()
            if native_writer:
                from atlas_writer_resident import open_patch
                opened=open_patch(opened)
            source = clear_seed_patch(source+"\n"+opened)
        if desktop_launcher_history:
            from atlas_desktop_launcher_history import patch
            source=patch(source)
        from atlas_rom_peephole import compact
        source=compact(source)
        if rom_tail_merge:
            from atlas_rom_tail_merge import merge_tails
            # Keep complete bootstrap and reserved fixed interrupt entries.
            prefix,mark,_=source.partition("\n(FAIL)\n")
            assert mark
            stable=first_pass((prefix+mark).splitlines())["FAIL"]+10
            source=merge_tails(source,min_pc=stable)
    lines = source.splitlines()
    if source_only:
        from hackasm import strip_line
        (output / "atlas_boot.asm").write_text(source)
        return {"rom_words":sum(bool(t:=strip_line(l)) and not t.startswith("(") for l in lines)}
    symbols = first_pass(lines)
    before = dict(symbols)
    binary = second_pass(lines, symbols)
    if symbols != before:
        raise ValueError("bootstrap contains unintended implicit RAM variables")
    (output / "atlas_boot.asm").write_text(source)
    (output / "atlas_boot.hack").write_text("\n".join(binary)+"\n")
    (output / "atlas_boot.hex").write_text("".join(f"{int(b,2):04x}\n" for b in binary))
    (output / "atlas_boot_screen.hex").write_text("".join(f"{w:04x}\n" for w in words))
    return {"rom_words": len(binary), "banner_nonzero_words": sum(bool(w) for w in words),
            "idle_pc": symbols["IDLE"], "failure_pc": symbols["FAIL"]}

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--services", action="store_true", help="include cooperative keyboard and timer HAL")
    cli.add_argument("--storage", action="store_true", help="include read-only sector HAL (implies services)")
    cli.add_argument("--filesystem", action="store_true", help="include AtlasFS superblock probe (implies storage)")
    cli.add_argument("--directory", action="store_true", help="include AtlasFS full directory validation (implies filesystem)")
    cli.add_argument("--lookup", action="store_true", help="include verified AtlasFS name lookup (implies directory)")
    cli.add_argument("--file-read", action="store_true", help="include bounded, checksum-verified file reads (implies lookup)")
    cli.add_argument("--console", action="store_true", help="include native monochrome console (implies file-read)")
    cli.add_argument("--shell", action="store_true", help="include native basic command shell (implies console)")
    cli.add_argument("--shell-fs", action="store_true", help="include native MOUNT/TYPE commands (implies shell)")
    cli.add_argument("--shell-dir", action="store_true", help="include native paginated DIR/MORE (implies shell-fs)")
    cli.add_argument("--native-dir-glob",action="store_true",help="opt-in native DIR mask filtering")
    cli.add_argument("--program", action="store_true", help="include native ATX1 interpreter entry (not yet shell-dispatched)")
    cli.add_argument("--shell-run", action="store_true", help="native RUN through verified AtlasFS file and ATX1 interpreter")
    cli.add_argument("--api",action="store_true",help="opt-in ATX2 SYS API (with --shell-run for RUN)")
    cli.add_argument("--display720",action="store_true",help="experimental MODE command and source-selection aperture, implies --text854")
    cli.add_argument("--text854",action="store_true",help="experimental native text-plane console, implies --api --shell-run, requires text MMIO")
    cli.add_argument("--graphics-api",action="store_true",help="EXPERIMENTAL opt-in ownership and staged native graphics API; implies --display720")
    cli.add_argument("--desktop-font",type=Path,help="EXPERIMENTAL DESKTOP/ESC shell profile using a local licensed font; implies --graphics-api")
    cli.add_argument("--desktop-pointer",action="store_true",help="EXPERIMENTAL semantic native pointer, needs --desktop-font and matching ABI 1.1 hardware")
    cli.add_argument("--desktop-cursor",action="store_true",help="EXPERIMENTAL atomic sprite zero cursor; needs --desktop-pointer and matching cursor capability")
    cli.add_argument("--shell-compact",action="store_true",help="EXPERIMENTAL shared static shell response prompt")
    cli.add_argument("--scene-compact",action="store_true",help="EXPERIMENTAL shared native scene dispatch and ABI-preserved setup")
    cli.add_argument("--cursor-compact",action="store_true",help="EXPERIMENTAL cursor run-length upload")
    cli.add_argument("--desktop-compact",action="store_true",help="EXPERIMENTAL share identical glyph setup routines in ROM")
    cli.add_argument("--sound-test",action="store_true",help="EXPERIMENTAL bounded PSG0 BEEP shell diagnostic")
    cli.add_argument("--monitor",action="store_true",help="EXPERIMENTAL native one-word ASM/DISASM; implies --text854")
    cli.add_argument("--monitor-symbols",action="store_true",help="EXPERIMENTAL named labels and deferred fixups; implies --monitor")
    cli.add_argument("--monitor-import",action="store_true",help="EXPERIMENTAL validated PUTHEX staging; implies --monitor-symbols")
    cli.add_argument("--app-text",action="store_true",help="EXPERIMENTAL native ATX3 TEXT shell lifecycle")
    cli.add_argument("--app-gui",action="store_true",help="EXPERIMENTAL native ATX3 GUI, FONT, RUNGUI and F1 mode switch")
    cli.add_argument("--native-basic",action="store_true",help="EXPERIMENTAL source BASIC file command in TEXT profile")
    cli.add_argument("--banner-compact",action="store_true",help="EXPERIMENTAL ROM-owned checked cold banner table")
    cli.add_argument("--scene-table",action="store_true",help="EXPERIMENTAL compact ROM-owned static desktop scene table")
    cli.add_argument("--match-compact",action="store_true",help="EXPERIMENTAL folded bounded command matcher")
    cli.add_argument("--shell-packed-responses",action="store_true",default=None,help="EXPERIMENTAL packed static shell response literals")
    cli.add_argument("--scene-text-runs",action="store_true",default=None,help="EXPERIMENTAL static text-run scene")
    cli.add_argument("--shared-hex",action="store_true",default=None,help="EXPERIMENTAL shared native hex formatter")
    cli.add_argument("--native-editor-services",action="store_true",help="EXPERIMENTAL dormant resident editor language services, no UI binding")
    cli.add_argument("--native-basic-unpack-safe",action="store_true",help="Nonoverlapping packed source unpack scratch")
    cli.add_argument("--native-editor-open",action="store_true",help="Experimental read-only native OPEN seed")
    cli.add_argument("--native-basic-compact",action="store_true",help="Optional compact exact native BASIC structural classifier")
    cli.add_argument("--shell-key-match",action="store_true",help="Optional lossless packed shell prefix dispatch")
    cli.add_argument("--native-basic-division",action="store_true",help="Experimental signed integer division in native BASIC")
    cli.add_argument("--rom-tail-merge",action="store_true",help="EXPERIMENTAL exact foreground cross-jump compaction")
    cli.add_argument("--native-basic-for",action="store_true",help="EXPERIMENTAL native signed FOR/NEXT")
    cli.add_argument("--native-basic-text",action="store_true",help="EXPERIMENTAL native PRINT ASCII literals")
    cli.add_argument("--native-writer",action="store_true",help="EXPERIMENTAL plain native Writer/WOPEN")
    args = cli.parse_args()
    print(json.dumps(build_boot(args.output, services=args.services, storage=args.storage, filesystem=args.filesystem, directory=args.directory, lookup=args.lookup, file_read=args.file_read, console=args.console, shell=args.shell, shell_fs=args.shell_fs, shell_dir=args.shell_dir, program=args.program, shell_run=args.shell_run, api=args.api,text854=args.text854,display720=args.display720,graphics_api=args.graphics_api,desktop_font=args.desktop_font,desktop_pointer=args.desktop_pointer,desktop_cursor=args.desktop_cursor,desktop_compact=args.desktop_compact,cursor_compact=args.cursor_compact,scene_compact=args.scene_compact,shell_compact=args.shell_compact,sound_test=args.sound_test,monitor=args.monitor,monitor_symbols=args.monitor_symbols,monitor_import=args.monitor_import,app_text=args.app_text,app_gui=args.app_gui,native_basic=args.native_basic,banner_compact=args.banner_compact,scene_table=args.scene_table,match_compact=args.match_compact,shell_packed_responses=args.shell_packed_responses,scene_text_runs=args.scene_text_runs,shared_hex=args.shared_hex,native_editor_services=args.native_editor_services,native_basic_division=args.native_basic_division,shell_key_match=args.shell_key_match,native_basic_compact=args.native_basic_compact,native_editor_open=args.native_editor_open,native_basic_unpack_safe=args.native_basic_unpack_safe,rom_tail_merge=args.rom_tail_merge,native_basic_for=args.native_basic_for,native_basic_text=args.native_basic_text,native_writer=args.native_writer,native_dir_glob=args.native_dir_glob), sort_keys=True))

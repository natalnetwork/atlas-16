"""Generate native single-word assembler for the bounded AtlasOS monitor.

Input: RAM157 length (1..24), RAM160..183 literal mnemonic.
Output: RAM14110 word (zero on error), RAM14111 success 0/1.
Return address: RAM14112. Scratch: RAM14113..14119,14132..14139.
No file, MMIO, executable RAM or arbitrary-address writes.
"""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("atlas_hackasm",ROOT/"Software/tools/hackasm.py")
isa=importlib.util.module_from_spec(spec);spec.loader.exec_module(isa)

def monitor_asm(*,compact=True):
    a=[]
    def emit(s):a.extend(s.split())
    def label(name):a.append("("+name+")")
    def jump(name):emit("@"+name+" 0;JMP")
    # Exact, injective 5-bit character code (zero reserved for padding).
    # Three left-aligned positions fit a positive 15-bit Hack A literal.
    # All characters outside this alphabet are rejected before packing;
    # neither ASCII truncation nor hashes can alias a legal mnemonic.
    alphabet=sorted(set("".join(isa.DEST_TABLE)+"".join(isa.COMP_TABLE)+"".join(isa.JUMP_TABLE)))
    codes={char:i+1 for i,char in enumerate(alphabet)}
    assert len(codes)<=31
    def key(token):
        assert len(token)<=3
        return sum(codes[ch]<<(10-5*i) for i,ch in enumerate(token))
    def compare_chain(entries,stem,miss):
        # D is the exact unsigned key/ASCII value. Successive subtraction
        # of nonnegative differences preserves equality at every entry.
        # Each cumulative subtraction is at most 32767; no signed test.
        prev=0
        for i,(value,_) in enumerate(entries):
            delta=value-prev;prev=value
            assert 0<=delta<=32767
            if delta:emit(f"@{delta} D=D-A")
            emit(f"@{stem}_{i} D;JEQ")
        jump(miss)
    def match_table(name,table,start,length,shift,done):
        if compact:
            entries=sorted((key(token),int(bits,2)<<shift) for token,bits in table.items())
            assert len({k for k,_ in entries})==len(entries)
            packed=f"MON_{name}_PACKED";stem=f"MON_{name}_KEY"
            # Scratch 14132..14135 is no longer live after shell copies
            # its argument. The original source offsets and length remain
            # untouched for the following grammar fields.
            emit(f"@{length} D=M @MON_BAD D;JLT @3 D=D-A @MON_BAD D;JGT @{start} D=M @160 D=D+A @14133 M=D @{length} D=D+M @14134 M=D")
            emit(f"@{packed} D=A @14132 M=D");jump("MON_PACK_TOKEN")
            label(packed)
            emit(f"@{done} D=A @14132 M=D @14119 D=M")
            compare_chain(entries,stem,"MON_BAD")
            for i,(_,value) in enumerate(entries):
                label(f"{stem}_{i}");emit(f"@{value} D=A");jump("MON_MATCH_HIT")
            return
        for i,(token,bits) in enumerate(table.items()):
            fail=f"MON_{name}_MISS_{i}"
            emit(f"@{length} D=M @{len(token)} D=D-A @{fail} D;JNE")
            for off,ch in enumerate(token):
                emit(f"@{start} D=M @{160+off} A=D+A D=M @{ord(ch)} D=D-A @{fail} D;JNE")
            value=int(bits,2)<<shift
            emit(f"@{value} D=A @14110 M=D+M")
            jump(done);label(fail)
        jump("MON_BAD")
    label("MON_ASSEMBLE")
    emit("@14110 M=0 @14111 M=0 @157 D=M @MON_BAD D;JLE @24 D=D-A @MON_BAD D;JGT @160 D=M @64 D=D-A @MON_A D;JEQ")
    # Dest '=' optional, jump ';' optional; indices are checked before parsing.
    emit("@14113 M=0 @14114 M=-1 @157 D=M @14115 M=D")
    label("MON_SCAN")
    emit("@14113 D=M @157 D=D-M @MON_FIELDS D;JEQ @14113 D=M @160 A=D+A D=M @61 D=D-A @MON_EQUAL D;JEQ")
    emit("@14113 D=M @160 A=D+A D=M @59 D=D-A @MON_SEMI D;JEQ")
    jump("MON_ADVANCE")
    label("MON_EQUAL")
    emit("@14114 D=M @MON_BAD D;JGE @14115 D=M @157 D=D-M @MON_BAD D;JNE @14113 D=M @MON_BAD D;JEQ @14114 M=D")
    jump("MON_ADVANCE")
    label("MON_SEMI")
    emit("@14115 D=M @157 D=D-M @MON_BAD D;JNE @14113 D=M @14115 M=D")
    label("MON_ADVANCE");emit("@14113 M=M+1");jump("MON_SCAN")
    label("MON_FIELDS")
    emit("@8191 D=!A @14110 M=D @14116 M=0 @14114 D=M @MON_NODEST D;JLT @14117 M=D @14118 M=D+1")
    jump("MON_DEST")
    label("MON_NODEST")
    emit("@14117 M=0 @14118 M=0")
    label("MON_DEST")
    match_table("DEST",isa.DEST_TABLE,14116,14117,3,"MON_COMP")
    label("MON_COMP")
    emit("@14115 D=M @14118 D=D-M @14117 M=D")
    match_table("COMP",isa.COMP_TABLE,14118,14117,6,"MON_JUMP")
    label("MON_JUMP")
    emit("@14115 D=M @157 D=D-M @MON_GOOD D;JEQ @14115 D=M+1 @14118 M=D @157 D=M @14118 D=D-M @14117 M=D @MON_BAD D;JLE")
    match_table("JUMP",{k:v for k,v in isa.JUMP_TABLE.items() if k},14118,14117,0,"MON_GOOD")
    # Numeric A instruction, 1..5 decimal digits, check BEFORE each multiply.
    label("MON_A")
    emit("@157 D=M @1 D=D-A @MON_BAD D;JLE @5 D=D-A @MON_BAD D;JGT @14113 M=1")
    label("MON_A_LOOP")
    emit("@14113 D=M @157 D=D-M @MON_GOOD D;JEQ @14113 D=M @160 A=D+A D=M @48 D=D-A @MON_BAD D;JLT @14119 M=D @9 D=D-A @MON_BAD D;JGT")
    emit("@14110 D=M @3276 D=D-A @MON_BAD D;JGT @MON_A_MUL D;JLT @14119 D=M @7 D=D-A @MON_BAD D;JGT")
    label("MON_A_MUL")
    # 2x stored in scratch; 8x then +2x + digit.
    emit("@14110 D=M D=D+M @14117 M=D D=D+M @14116 M=D D=D+M @14117 D=D+M @14119 D=D+M @14110 M=D @14113 M=M+1")
    jump("MON_A_LOOP")
    label("MON_GOOD");emit("@14111 M=1 @14112 A=M 0;JMP")
    label("MON_BAD");emit("@14110 M=0 @14111 M=0 @14112 A=M 0;JMP")
    # DISASM: RAM14110 input; RAM14120..14131 NUL-terminated output.
    # Reject undefined encodings and never execute the inspected word.
    def put_chars(chars):
        for ch in chars:
            emit(f"@{ord(ch)} D=A @14113 A=M M=D @14113 M=M+1")
    def decode(name,table,mask,shift,done,prefix="",suffix=""):
        if compact:
            entries=sorted((int(bits,2)<<shift,token) for token,bits in table.items())
            stem=f"MON_DIS_{name}_KEY";ret=f"MON_DIS_{name}_SUFFIX" if suffix else done
            if prefix:
                # The jump code 000 has no delimiter and no token.
                # All other codes get the validated canonical delimiter.
                emit(f"@14110 D=M @{mask} D=D&A @{done} D;JEQ")
                put_chars(prefix)
            emit(f"@{ret} D=A @14132 M=D @14110 D=M @{mask} D=D&A")
            compare_chain(entries,stem,"MON_DIS_BAD")
            for i,(_,token) in enumerate(entries):
                label(f"{stem}_{i}")
                if token:emit(f"@{key(token)} D=A");jump("MON_UNPACK_TOKEN")
                else:jump(done)
            if suffix:
                label(ret);put_chars(suffix);jump(done)
            return
        emit(f"@14110 D=M @{mask} D=D&A @14114 M=D")
        for i,(token,bits) in enumerate(table.items()):
            fail=f"MON_DIS_{name}_MISS_{i}"
            emit(f"@14114 D=M @{int(bits,2)<<shift} D=D-A @{fail} D;JNE")
            if token:put_chars(prefix+token+suffix)
            jump(done);label(fail)
        jump("MON_DIS_BAD")
    label("MON_DISASSEMBLE")
    emit("@14111 M=0 @14120 M=0 D=A @14113 M=D @14110 D=M @MON_DIS_A D;JGE @24576 D=D&A @24576 D=D-A @MON_DIS_BAD D;JNE")
    decode("DEST",isa.DEST_TABLE,56,3,"MON_DIS_COMP",suffix="=")
    label("MON_DIS_COMP")
    decode("COMP",isa.COMP_TABLE,8128,6,"MON_DIS_JUMP")
    label("MON_DIS_JUMP")
    decode("JUMP",isa.JUMP_TABLE,7,0,"MON_DIS_GOOD",prefix=";")
    label("MON_DIS_A")
    put_chars("@")
    emit("@14110 D=M @14115 M=D @14117 M=0")
    for power in [10000,1000,100,10,1]:
        loop=f"MON_DEC_{power}_LOOP";end=f"MON_DEC_{power}_END";skip=f"MON_DEC_{power}_SKIP"
        emit("@14116 M=0")
        label(loop);emit(f"@14115 D=M @{power} D=D-A @{end} D;JLT @14115 M=D @14116 M=M+1");jump(loop)
        label(end)
        if power!=1:
            emit(f"@14117 D=M @MON_DEC_{power}_PRINT D;JNE @14116 D=M @{skip} D;JEQ")
            label(f"MON_DEC_{power}_PRINT")
        emit("@14117 M=1 @14116 D=M @48 D=D+A @14113 A=M M=D @14113 M=M+1")
        label(skip)
    jump("MON_DIS_GOOD")
    label("MON_DIS_GOOD");emit("@14113 A=M M=0 @14111 M=1 @14112 A=M 0;JMP")
    label("MON_DIS_BAD");emit("@14120 M=0 @14111 M=0 @14112 A=M 0;JMP")
    if compact:
        # Fixed three iterations, left-aligned, zero-padded. RAM14133 is
        # the source pointer, 14134 is its validated exclusive end,
        # 14135 the remaining slots, 14119 the packed token, 14132 return.
        label("MON_PACK_TOKEN");emit("@14119 M=0 @3 D=A @14135 M=D")
        label("MON_PACK_SLOT");emit("@14119 D=M")
        for _ in range(5):emit("D=D+M M=D")
        emit("@14133 D=M @14134 D=D-M @MON_PACK_NEXT D;JEQ @14133 A=M D=M")
        char_entries=[(ord(ch),codes[ch]) for ch in alphabet]
        compare_chain(char_entries,"MON_PACK_CHAR","MON_BAD")
        for i,(_,value) in enumerate(char_entries):
            label(f"MON_PACK_CHAR_{i}");emit(f"@{value} D=A");jump("MON_PACK_DIGIT")
        label("MON_PACK_DIGIT");emit("@14119 M=D+M @14133 M=M+1")
        label("MON_PACK_NEXT");emit("@14135 MD=M-1 @MON_PACK_SLOT D;JGT @14132 A=M 0;JMP")
        label("MON_MATCH_HIT");emit("@14110 M=D+M @14132 A=M 0;JMP")
        # Canonical packed key is a ROM literal, not a guest-controlled
        # pointer. Shift left by five and mask out bit 15 each step.
        # The nonzero top digit maps back to one exact ASCII character.
        label("MON_UNPACK_TOKEN");emit("@14119 M=D")
        label("MON_UNPACK_NEXT");emit("@14119 D=M @MON_UNPACK_DONE D;JEQ @31744 D=D&A")
        unpack_entries=[(codes[ch]<<10,ord(ch)) for ch in alphabet]
        compare_chain(unpack_entries,"MON_UNPACK_CHAR","MON_DIS_BAD")
        for i,(_,value) in enumerate(unpack_entries):
            label(f"MON_UNPACK_CHAR_{i}");emit(f"@{value} D=A");jump("MON_UNPACK_EMIT")
        label("MON_UNPACK_EMIT");emit("@14113 A=M M=D @14113 M=M+1 @14119 D=M")
        for _ in range(5):emit("D=D+M M=D")
        emit("@32767 D=D&A @14119 M=D");jump("MON_UNPACK_NEXT")
        label("MON_UNPACK_DONE");emit("@14132 A=M 0;JMP")
    return "\n".join(a)+"\n"

def monitor_matchers(symbols=False,hex_import=False,folded_base=None):
    """Only exact command or space-delimited argument; command case folded."""
    a=[]
    for verb in ("ASM","DISASM","PUT","LIST","MONLEN","MONCLR","MONITOR","LEN","CLR")+(("LABEL",) if symbols else ())+(("PUTHEX",) if hex_import else ()):
        n=len(verb);fail=f"SHELL_MON_NOT_{verb}"
        a += ["@157","D=M",f"@{n}","D=D-A",f"@{fail}","D;JLT"]
        for i,c in enumerate(verb):
            ok=f"SHELL_MON_{verb}_{i}"
            if folded_base is not None:
                a += [f"@{folded_base+i}","D=M",f"@{ord(c)}","D=D-A",f"@{fail}","D;JNE"]
            else:
                a += [f"@{160+i}","D=M",f"@{ord(c)}","D=D-A",f"@{ok}","D;JEQ",
                      f"@{160+i}","D=M",f"@{ord(c.lower())}","D=D-A",f"@{fail}","D;JNE",f"({ok})"]
        if verb in ("MONLEN","MONCLR","MONITOR","LEN","CLR"):
            a += ["@157","D=M",f"@{n}","D=D-A",f"@SHELL_MON_{dict(LEN='MONLEN',CLR='MONCLR').get(verb,verb)}","D;JEQ",f"@{fail}","0;JMP"]
        else:a += ["@157","D=M",f"@{n}","D=D-A","@SHELL_MON_USAGE","D;JEQ"]
        if verb not in ("MONLEN","MONCLR","MONITOR","LEN","CLR"):a += [f"@{160+n}","D=M","@32","D=D-A",f"@{fail}","D;JNE",
                   "@157","D=M",f"@{n+1}","D=D-A","@SHELL_MON_USAGE","D;JLE",
                   f"@SHELL_MON_{verb}","0;JMP"]
        a += [f"({fail})"]
    return a

def monitor_shell_asm(symbols=False,hex_import=False,shared_hex=False):
    a=[]
    def emit(s):a.extend(s.split())
    def label(name):a.append("("+name+")")
    def jump(name):emit("@"+name+" 0;JMP")
    def literal_at(s,addr):
        for i,ch in enumerate(s):emit(f"@{ord(ch)} D=A @{addr+i} M=D")
    # Every persistent count is untrusted before indexing the private buffer.
    label("SHELL_MON_BUFFER_CHECK")
    emit("@14140 D=M @SHELL_MON_RANGE D;JLT @128 D=D-A @SHELL_MON_RANGE D;JGT @14140 D=M @14142 A=M 0;JMP")
    label("SHELL_MON_MONCLR")
    emit("@14140 M=0")
    if symbols:emit("@14143 M=0")
    jump("SHELL_MON_CLEARED")
    label("SHELL_MON_MONLEN")
    emit("@SHELL_MON_LEN_OK D=A @14142 M=D @SHELL_MON_BUFFER_CHECK 0;JMP")
    label("SHELL_MON_LEN_OK")
    emit("@14110 M=D @3 D=A @14141 M=D");jump("SHELL_MON_DIS_EXEC")
    label("SHELL_MON_LIST")
    emit("@SHELL_MON_LIST_COUNT_OK D=A @14142 M=D @SHELL_MON_BUFFER_CHECK 0;JMP")
    label("SHELL_MON_LIST_COUNT_OK")
    emit("@157 D=M @4 D=D-A @157 M=D @64 D=A @160 M=D @14132 M=1")
    label("SHELL_MON_LIST_COPY")
    emit("@14132 D=M @157 D=D-M @SHELL_MON_LIST_PARSE D;JEQ @14132 D=M @164 A=D+A D=M @14133 M=D @14132 D=M @160 D=D+A @14134 M=D @14133 D=M @14134 A=M M=D @14132 M=M+1")
    jump("SHELL_MON_LIST_COPY")
    label("SHELL_MON_LIST_PARSE")
    emit("@SHELL_MON_LIST_PARSED D=A @14112 M=D @MON_ASSEMBLE 0;JMP")
    label("SHELL_MON_LIST_PARSED")
    emit("@14111 D=M @SHELL_MON_SYNTAX D;JEQ @14110 D=M @14140 D=D-M @SHELL_MON_RANGE D;JGE")
    if symbols:
        emit("@14110 D=M @14624 A=D+A D=M @SHELL_MON_RANGE D;JLT @16 D=D-A @SHELL_MON_RANGE D;JGT @14110 D=M @14624 A=D+A D=M @SHELL_MON_UNRESOLVED D;JNE")
    emit("@14110 D=M @14200 A=D+A D=M @14110 M=D @2 D=A @14141 M=D")
    jump("SHELL_MON_DIS_EXEC")
    label("SHELL_MON_PUT")
    emit("@SHELL_MON_PUT_COUNT_OK D=A @14142 M=D @SHELL_MON_BUFFER_CHECK 0;JMP")
    label("SHELL_MON_PUT_COUNT_OK")
    emit("@128 D=D-A @SHELL_MON_FULL D;JEQ @14141 M=1");jump("SHELL_MON_COPY_INIT")
    label("SHELL_MON_ASM")
    emit("@14141 M=0")
    label("SHELL_MON_COPY_INIT")
    # Copy argument to the bounded input buffer, lower addresses first.
    emit("@157 D=M @4 D=D-A @157 M=D @14132 M=0")
    label("SHELL_MON_COPY")
    emit("@14132 D=M @157 D=D-M @SHELL_MON_CALL_ASM D;JEQ @14132 D=M @164 A=D+A D=M @14133 M=D @14132 D=M @160 D=D+A @14134 M=D @14133 D=M @14134 A=M M=D @14132 M=M+1")
    jump("SHELL_MON_COPY")
    label("SHELL_MON_CALL_ASM")
    if symbols:
        emit("@14144 M=0 @160 D=M @64 D=D-A @SHELL_MON_NUMERIC D;JNE @157 D=M @1 D=D-A @SHELL_MON_NUMERIC D;JLE @161 D=M @48 D=D-A @MON_SYM_WORD D;JLT @9 D=D-A @MON_SYM_WORD D;JGT")
        label("SHELL_MON_NUMERIC")
    emit("@SHELL_MON_ASM_DONE D=A @14112 M=D @MON_ASSEMBLE 0;JMP")
    label("SHELL_MON_ASM_DONE")
    emit("@14111 D=M @SHELL_MON_SYNTAX D;JEQ @14141 D=M @SHELL_MON_SINGLE D;JEQ")
    # Append exactly once only after successful assembly and validated count.
    emit("@14140 D=M @14200 D=D+A @14134 M=D @14110 D=M @14134 A=M M=D")
    if symbols:
        emit("@14140 D=M @14624 D=D+A @14134 M=D @14144 D=M @14134 A=M M=D")
    emit("@14140 M=M+1")
    if symbols:emit("@14144 D=M @SHELL_MON_FORWARD D;JNE")
    emit("@56 D=A @188 M=D")
    jump("SHELL_MON_ASM_OUTPUT")
    label("SHELL_MON_SINGLE");emit("@52 D=A @188 M=D")
    label("SHELL_MON_ASM_OUTPUT")
    literal_at("\n0x",192)
    if shared_hex:
        emit("@14110 D=M @157 M=D @195 D=A @159 M=D");jump("SHELL_HEX_WORD")
        label("SHELL_MON_HEX_DONE")
    else:
        # Four nibbles, high to low; masks avoid signed shift or new opcodes.
        for nibble in range(3,-1,-1):
            emit("@14132 M=0")
            for bit in range(4):
                pos=4*nibble+bit;skip=f"SHELL_MON_HEX_SKIP_{pos}"
                emit("@32767 D=!A" if pos==15 else f"@{1<<pos} D=A")
                emit(f"@14110 D=D&M @{skip} D;JEQ @{1<<bit} D=A @14132 M=D+M")
                label(skip)
            alpha=f"SHELL_MON_NIBBLE_ALPHA_{nibble}";store=f"SHELL_MON_NIBBLE_STORE_{nibble}"
            emit(f"@14132 D=M @10 D=D-A @{alpha} D;JGE @14132 D=M @48 D=D+A @{store} 0;JMP")
            label(alpha);emit("@14132 D=M @55 D=D+A");label(store);emit(f"@{195+3-nibble} M=D")
    literal_at("\nATLAS> ",199);emit("@207 M=0");jump("SHELL_START_OUTPUT")
    if hex_import:
        label("SHELL_MON_PUTHEX")
        emit("@SHELL_MON_PUTHEX_COUNT_OK D=A @14142 M=D @SHELL_MON_BUFFER_CHECK 0;JMP")
        label("SHELL_MON_PUTHEX_COUNT_OK")
        emit("@128 D=D-A @SHELL_MON_FULL D;JEQ @4 D=A @14141 M=D @14144 M=0")
        jump("SHELL_MON_HEX_PARSE")
    label("SHELL_MON_DISASM");emit("@14141 M=0")
    if hex_import:label("SHELL_MON_HEX_PARSE")
    # Four literal HEX digits, optionally 0x prefix. Everything else is rejected.
    emit("@157 D=M @11 D=D-A @SHELL_MON_DIS_SHORT D;JEQ @157 D=M @13 D=D-A @SHELL_MON_SYNTAX D;JNE @167 D=M @48 D=D-A @SHELL_MON_SYNTAX D;JNE @168 D=M @120 D=D-A @SHELL_MON_DIS_LONG D;JEQ @168 D=M @88 D=D-A @SHELL_MON_SYNTAX D;JNE")
    label("SHELL_MON_DIS_LONG");emit("@169 D=A");jump("SHELL_MON_HEX_INIT")
    label("SHELL_MON_DIS_SHORT");emit("@167 D=A")
    label("SHELL_MON_HEX_INIT");emit("@14132 M=D @14110 M=0 @4 D=A @14133 M=D")
    label("SHELL_MON_HEX_LOOP")
    emit("@14132 A=M D=M @14134 M=D @48 D=D-A @SHELL_MON_HEX_ALPHA D;JLT @9 D=D-A @SHELL_MON_HEX_ALPHA D;JGT @14134 D=M @48 D=D-A")
    jump("SHELL_MON_HEX_ACC")
    label("SHELL_MON_HEX_ALPHA")
    emit("@14134 D=M @65 D=D-A @SHELL_MON_HEX_LOWER D;JLT @5 D=D-A @SHELL_MON_HEX_LOWER D;JGT @14134 D=M @55 D=D-A")
    jump("SHELL_MON_HEX_ACC")
    label("SHELL_MON_HEX_LOWER")
    emit("@14134 D=M @97 D=D-A @SHELL_MON_SYNTAX D;JLT @5 D=D-A @SHELL_MON_SYNTAX D;JGT @14134 D=M @87 D=D-A")
    label("SHELL_MON_HEX_ACC")
    emit("@14134 M=D @14110 D=M D=D+M M=D D=D+M M=D D=D+M M=D D=D+M @14134 D=D+M @14110 M=D @14132 M=M+1 @14133 MD=M-1 @SHELL_MON_HEX_LOOP D;JGT")
    label("SHELL_MON_DIS_EXEC");emit("@SHELL_MON_DIS_DONE D=A @14112 M=D @MON_DISASSEMBLE 0;JMP")
    label("SHELL_MON_DIS_DONE")
    if hex_import:emit("@14141 D=M @4 D=D-A @SHELL_MON_ASM_DONE D;JEQ")
    emit("@14111 D=M @SHELL_MON_SYNTAX D;JEQ @14141 D=M @3 D=D-A @SHELL_MON_LEN_OUTPUT D;JEQ @14141 D=M @2 D=D-A @SHELL_MON_LIST_OUTPUT D;JEQ @53 D=A @188 M=D")
    jump("SHELL_MON_DIS_OUTPUT")
    label("SHELL_MON_LIST_OUTPUT");emit("@57 D=A @188 M=D")
    label("SHELL_MON_DIS_OUTPUT")
    emit("@10 D=A @192 M=D @14120 D=A @14132 M=D @193 D=A @14133 M=D")
    jump("SHELL_MON_DIS_COPY")
    label("SHELL_MON_LEN_OUTPUT");emit("@59 D=A @188 M=D")
    literal_at("\nWORDS ",192);emit("@14121 D=A @14132 M=D @199 D=A @14133 M=D")
    label("SHELL_MON_DIS_COPY")
    emit("@14132 A=M D=M @SHELL_MON_DIS_PROMPT D;JEQ @14133 A=M M=D @14132 M=M+1 @14133 M=M+1")
    jump("SHELL_MON_DIS_COPY")
    label("SHELL_MON_DIS_PROMPT")
    for ch in "\nATLAS> ":emit(f"@{ord(ch)} D=A @14133 A=M M=D @14133 M=M+1")
    emit("@14133 A=M M=0");jump("SHELL_START_OUTPUT")
    return "\n".join(a)+"\n"

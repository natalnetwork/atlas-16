"""Optional native label stage: 16 fixed names, forward fixups by program index.

Names 1..8 uppercase ASCII letters/digits/underscore, letter first.
Table 14464..14623: 16 slots of length, eight chars, value (-1 unresolved).
Tag words 14624..14751 correspond exactly to the 128 staged words.
No execution, address input, file write or unrestricted memory access.
"""
def monitor_symbol_asm():
    a=[]
    def emit(s):a.extend(s.split())
    def label(s):a.append("("+s+")")
    def jump(s):emit("@"+s+" 0;JMP")
    # User command points into bounded shell line. Buffer count must be valid.
    label("SHELL_MON_LABEL")
    emit("@MON_SYM_LABEL_COUNT D=A @14142 M=D @SHELL_MON_BUFFER_CHECK 0;JMP")
    label("MON_SYM_LABEL_COUNT")
    emit("@14140 D=M @14155 M=D @2 D=A @14145 M=D @166 D=A @14147 M=D @157 D=M @6 D=D-A @14148 M=D")
    jump("MON_SYM_SEARCH")
    # ASM/PUT normalized argument begins at RAM160.
    label("MON_SYM_WORD")
    emit("@14141 D=M @14145 M=D @161 D=A @14147 M=D @157 D=M-1 @14148 M=D")
    label("MON_SYM_SEARCH")
    emit("@14144 M=0 @14143 D=M @SHELL_MON_RANGE D;JLT @16 D=D-A @SHELL_MON_RANGE D;JGT @14148 D=M @SHELL_MON_SYNTAX D;JLE @8 D=D-A @SHELL_MON_SYNTAX D;JGT @14151 M=0")
    # Validate all characters before table lookup or modification.
    label("MON_SYM_VALIDATE")
    emit("@14151 D=M @14148 D=D-M @MON_SYM_PREDEF D;JEQ @14147 D=M @14151 A=D+M D=M @14152 M=D @65 D=D-A @MON_SYM_NOT_LETTER D;JLT @25 D=D-A @MON_SYM_CHAR_OK D;JLE")
    label("MON_SYM_NOT_LETTER")
    emit("@14151 D=M @SHELL_MON_SYNTAX D;JEQ @14152 D=M @95 D=D-A @MON_SYM_CHAR_OK D;JEQ @14152 D=M @48 D=D-A @SHELL_MON_SYNTAX D;JLT @9 D=D-A @SHELL_MON_SYNTAX D;JGT")
    label("MON_SYM_CHAR_OK");emit("@14151 M=M+1");jump("MON_SYM_VALIDATE")
    label("MON_SYM_PREDEF")
    # Compact classic predefined names. R registers handled arithmetically.
    emit("@14147 A=M D=M @82 D=D-A @MON_SYM_NAMED_PREDEF D;JNE @14148 D=M @2 D=D-A @MON_SYM_REG_ONE D;JEQ @14148 D=M @3 D=D-A @MON_SYM_NAMED_PREDEF D;JNE @14147 D=M @1 A=D+A D=M @49 D=D-A @MON_SYM_NAMED_PREDEF D;JNE @14147 D=M @2 A=D+A D=M @48 D=D-A @MON_SYM_NAMED_PREDEF D;JLT @5 D=D-A @MON_SYM_NAMED_PREDEF D;JGT @14147 D=M @2 A=D+A D=M @38 D=D-A")
    jump("MON_SYM_PREDEF_VALUE")
    label("MON_SYM_REG_ONE")
    emit("@14147 D=M @1 A=D+A D=M @48 D=D-A @MON_SYM_NAMED_PREDEF D;JLT @9 D=D-A @MON_SYM_NAMED_PREDEF D;JGT @14147 D=M @1 A=D+A D=M @48 D=D-A")
    jump("MON_SYM_PREDEF_VALUE")
    label("MON_SYM_NAMED_PREDEF")
    for name,value in [("SP",0),("LCL",1),("ARG",2),("THIS",3),("THAT",4),("SCREEN",16384),("KBD",24576)]:
        fail="MON_SYM_PREDEF_NOT_"+name
        emit(f"@14148 D=M @{len(name)} D=D-A @{fail} D;JNE")
        for off,ch in enumerate(name):
            emit(f"@14147 D=M @{off} A=D+A D=M @{ord(ch)} D=D-A @{fail} D;JNE")
        emit(f"@{value} D=A");jump("MON_SYM_PREDEF_VALUE");label(fail)
    jump("MON_SYM_SCAN_INIT")
    label("MON_SYM_PREDEF_VALUE")
    emit("@14110 M=D @14145 D=M @2 D=D-A @SHELL_MON_SYNTAX D;JEQ @14111 M=1");jump("SHELL_MON_ASM_DONE")
    # Search bounded fixed entries. No name access outside the table.
    label("MON_SYM_SCAN_INIT")
    emit("@14464 D=A @14150 M=D @14149 M=0")
    label("MON_SYM_SCAN")
    emit("@14149 D=M @14143 D=D-M @MON_SYM_NEW D;JEQ @14150 A=M D=M @14148 D=D-M @MON_SYM_NEXT D;JNE @14151 M=0")
    label("MON_SYM_COMPARE")
    emit("@14151 D=M @14148 D=D-M @MON_SYM_FOUND D;JEQ @14147 D=M @14151 A=D+M D=M @14152 M=D @14150 D=M+1 @14151 A=D+M D=M @14152 D=D-M @MON_SYM_NEXT D;JNE @14151 M=M+1")
    jump("MON_SYM_COMPARE")
    label("MON_SYM_NEXT")
    emit("@14149 M=M+1 @10 D=A @14150 M=D+M");jump("MON_SYM_SCAN")
    label("MON_SYM_NEW")
    emit("@14145 D=M @SHELL_MON_UNDEFINED D;JEQ @14143 D=M @16 D=D-A @SHELL_MON_SYMFULL D;JEQ @14148 D=M @14150 A=M M=D @14151 M=0")
    label("MON_SYM_COPY")
    emit("@14151 D=M @14148 D=D-M @MON_SYM_NEW_VALUE D;JEQ @14147 D=M @14151 A=D+M D=M @14152 M=D @14150 D=M+1 @14151 D=D+M @14153 M=D @14152 D=M @14153 A=M M=D @14151 M=M+1")
    jump("MON_SYM_COPY")
    label("MON_SYM_NEW_VALUE")
    # Slot visible only after all fields are initialized.
    emit("@14150 D=M @9 A=D+A M=-1 @14143 M=M+1")
    label("MON_SYM_FOUND")
    emit("@14150 D=M @9 D=D+A @14154 M=D @14154 A=M D=M @14159 M=D @14145 D=M @2 D=D-A @MON_SYM_DEFINE D;JEQ @14159 D=M @MON_SYM_UNRESOLVED D;JLT @128 D=D-A @SHELL_MON_RANGE D;JGT @14159 D=M @14110 M=D @14111 M=1")
    jump("SHELL_MON_ASM_DONE")
    label("MON_SYM_UNRESOLVED")
    emit("@14159 D=M+1 @SHELL_MON_RANGE D;JNE @14145 D=M @SHELL_MON_UNDEFINED D;JEQ @14149 D=M+1 @14144 M=D @14110 M=0 @14111 M=1")
    jump("SHELL_MON_ASM_DONE")
    label("MON_SYM_DEFINE")
    emit("@14159 D=M+1 @SHELL_MON_DUPLICATE D;JNE @14155 D=M @14154 A=M M=D @14149 D=M+1 @14144 M=D @14156 M=0")
    # Resolve only the exact symbol tag and only within the valid program count.
    label("MON_SYM_RESOLVE")
    emit("@14156 D=M @14140 D=D-M @SHELL_MON_DEFINED D;JEQ @14156 D=M @14624 D=D+A @14157 M=D @14157 A=M D=M @14144 D=D-M @MON_SYM_RESOLVE_NEXT D;JNE @14156 D=M @14200 D=D+A @14153 M=D @14155 D=M @14153 A=M M=D @14157 A=M M=0")
    label("MON_SYM_RESOLVE_NEXT");emit("@14156 M=M+1");jump("MON_SYM_RESOLVE")
    return "\n".join(a)+"\n"

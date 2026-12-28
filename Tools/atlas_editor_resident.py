"""Experimental native editor service placement in the complete resident ROM.

Only links dormant trusted entries; no shell/UI caller or physical allocation.
The six isolated ASM routines retain their original fixture layout; this
explicit numeric-address conversion is for the resident profile only.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
FILES=("native_setup_load","native_setup_stage","native_document_lex",
       "native_word_class","native_indent_plan","native_extension_detect")
# RAM address conversions for the well-defined private ABI ranges. Boundary
# literals (including one-past theme/ASL) follow their respective tables.
def resident_address(value,name):
    if 3110<=value<=3190:return 9668+value-3110
    if 6220<=value<=6246:return 6840+value-6220
    if 6248<=value<=6268:return 6756+value-6248
    if 6400<=value<6500:return 6144+value-6400
    if 6500<=value<6656:return 9749+value-6500
    if 6656<=value<7168:return 6244+value-6656
    if value==6144:return 6776 # ASW/ASE filename/token base
    if value==7168:return 256  # immutable editor source
    if value==8192:return 256 if name=="native_setup_load" else 1280
    if value==9216:return 5120 # committed classes
    # Resident capacity is explicitly smaller than standalone service:
    # ASW/ASP1 occupy one 1024-word stage, disjoint from committed classes.
    if name in ("native_setup_load","native_setup_stage") and value==1792:return 1024
    if name=="native_setup_load" and value==3584:return 2048
    if name=="native_word_class" and value==2048:return 1024
    return value
def resident_source():
    result=[]
    for name in FILES:
        path=ROOT/"Software/os"/(name+".asm")
        text=path.read_text()
        # Comments in the source describe the isolated ABI. Keep them out
        # of the generated resident listing so they cannot mislabel RAM.
        lines=[line for line in text.splitlines() if not line.lstrip().startswith("//")]
        code="\n".join(lines)
        relocated=re.sub(r"(?m)^@(\d+)$",lambda m:"@"+str(resident_address(int(m[1]),name)),code)
        if name=="native_document_lex":
            # 6500 denotes both the old ASL exclusive end and the
            # first quote-descriptor scratch word. Only the reserved
            # scan comparison uses the table boundary, not scratch.
            old="@9749\nD=D-A\n@LX_RESERVED"
            assert relocated.count(old)==1
            relocated=relocated.replace(old,"@6244\nD=D-A\n@LX_RESERVED")
        result.append(f"// Isolated {name} relocated to explicit resident editor ABI.\n"+relocated)
    return "\n".join(result)+"\n"

def setup_shell_source():
    """Explicit SETUP NAME.ASP via the existing verified file read path.
    This is only the profile resource loader, not a document/editor UI.
    """
    return """(SHELL_SETUP)
@5
D=A
@9664
M=D
@6
D=A
@9665
M=D
@SHELL_FILE_COMMAND
0;JMP
(SHELL_SETUP_READ)
// Shared file dispatch has verified the file; check its minimum header
// length before we inspect its profile ID. SETUP_LOAD validates the rest.
@131
D=M
@20
D=D-A
@SHELL_SETUP_ERROR
D;JLT
@4099
D=M
@9675
M=D
@SHELL_SETUP_LOADED
D=A
@9676
M=D
@SETUP_LOAD
0;JMP
(SHELL_SETUP_LOADED)
@9677
D=M
@1
D=D-A
@SHELL_SETUP_OK
D;JEQ
@9677
D=M
@3
D=D-A
@SHELL_APP_QUARANTINE
D;JEQ
@SHELL_SETUP_ERROR
0;JMP
"""

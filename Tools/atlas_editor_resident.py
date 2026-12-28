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

def editor_renderer_source():
    """Trusted syntax pass over the already-validated copied ATX3 view.

    9905 editor filename identity; 9906 frame payload pointer; 9907 len;
    9908 trusted return; 9909 result (0 plain,1 classified,2 uncertain
    bank ownership). 9910 TEXT color multiply scratch. This path is
    serialized after app event commit, before view raster publication.
    """
    return """(EDITOR_LEX_VIEW)
@9909
M=0
@9905
D=M
@EDITOR_LEX_RETURN
D;JEQ
@9906
D=M
@EDITOR_LEX_RETURN
D;JLT
@28932
D=D-A
@EDITOR_LEX_RETURN
D;JLT
@9907
D=M
@EDITOR_LEX_RETURN
D;JLT
@1024
D=D-A
@EDITOR_LEX_RETURN
D;JGT
@9906
D=M
@32436
D=A-D
@9907
D=D-M
@EDITOR_LEX_RETURN
D;JLT
@9668
D=M
@1
D=D-A
@EDITOR_LEX_PROFILE_A
D;JEQ
D=D-1
@EDITOR_LEX_RETURN
D;JNE
@9673
D=M
@EDITOR_LEX_PROFILE
0;JMP
(EDITOR_LEX_PROFILE_A)
@9670
D=M
(EDITOR_LEX_PROFILE)
@9675
M=D
@EDITOR_LEX_STAGED
D=A
@9676
M=D
@SETUP_STAGE
0;JMP
(EDITOR_LEX_STAGED)
@9677
D=M
@3
D=D-A
@EDITOR_LEX_UNCERTAIN
D;JEQ
@9677
D=M
@1
D=D-A
@EDITOR_LEX_RETURN
D;JNE
@9698
D=M
@EDITOR_LEX_RETURN
D;JEQ
// SETUP_STAGE restores the caller's protected frame bank before return.
@9906
D=M
@9686
M=D
@256
D=A
@9687
M=D
@9907
D=M
@9688
M=D
@EDITOR_LEX_COPIED
D=A
@9689
M=D
@SL_COPY
0;JMP
(EDITOR_LEX_COPIED)
@9701
D=M
@9759
M=D
@100
D=A
@9760
M=D
@9907
D=M
@9761
M=D
@EDITOR_LEX_DONE
D=A
@9762
M=D
@DOCUMENT_LEX
0;JMP
(EDITOR_LEX_DONE)
@9763
D=M
@1
D=D-A
@EDITOR_LEX_RETURN
D;JNE
@9764
D=M
@9907
D=D-M
@EDITOR_LEX_RETURN
D;JNE
@9909
M=1
@EDITOR_LEX_RETURN
0;JMP
(EDITOR_LEX_UNCERTAIN)
@2
D=A
@9909
M=D
(EDITOR_LEX_RETURN)
@9908
A=M
0;JMP
"""

def editor_identity_patch(s):
    """Only the verified exact file name EDIT.ATX opts into editor colors."""
    anchor="(SHELL_APP_BEGIN)\n"
    assert s.count(anchor)==1
    code=["@9905","M=0","@93","D=M","@8","D=D-A","@EDITOR_ID_DONE","D;JNE"]
    for a,word in zip(range(94,98),(0x4445,0x5449,0x412e,0x5854)):
        code += [f"@{a}","D=M",f"@{word}","D=D-A","@EDITOR_ID_DONE","D;JNE"]
    code += ["@9905","M=1","(EDITOR_ID_DONE)"]
    s=s.replace(anchor,anchor+"\n".join(code)+"\n",1)
    for label in ("SHELL_APP_RESTORE_OK","SHELL_APP_QUARANTINE"):
        anchor=f"({label})\n";assert s.count(anchor)==1
        s=s.replace(anchor,anchor+"@9905\nM=0\n@9909\nM=0\n@9912\nM=0\n",1)
    anchor="(SHELL_APP_SEND_KEY)\n@2803\nM=D\n"
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+"@9912\nM=0\n@2803\nD=M\n@10\nD=D-A\n@EDITOR_KEY_READY\nD;JNE\n@EDITOR_KEY_READY\nD=A\n@9913\nM=D\n@EDITOR_PLAN_PREP\n0;JMP\n(EDITOR_KEY_READY)\n",1)
    anchor="(SHELL_APP_KEY_DONE)\n";assert s.count(anchor)==1
    s=s.replace(anchor,anchor+"@9912\nM=0\n",1)
    return s

def _lex_call(offset,length,caret,ret,bad):
    return "\n".join([f"@{offset}","D=M","@28932","D=D+A","@9906","M=D",
        f"@{length}","D=M","@9907","M=D",f"@{caret}","D=M","@9911","M=D",f"@{ret}","D=A","@9908","M=D",
        "@EDITOR_LEX_VIEW","0;JMP",f"({ret})","@9909","D=M","@2","D=D-A",f"@{bad}","D;JEQ"])+"\n"

def text_color_patch(s):
    anchor="(A3T_VIEW_RECORD)\n";assert s.count(anchor)==1
    s=s.replace(anchor,anchor+_lex_call(2946,2947,2945,"A3T_SYNTAX_READY","A3T_BAD"),1)
    anchor="(A3T_DRAW_ADDR)\n@2952\nM=D\n@2961\nD=M\n@7680\nD=D+A\n@2952"
    assert s.count(anchor)==1
    code=["(A3T_DRAW_ADDR)","@2952","M=D","@9909","D=M","@A3T_SYNTAX_PLAIN","D;JEQ",
          "@2947","D=M","@2954","D=D-M","@5120","A=D+A","D=M","@6760","A=D+A","D=M","@9910","M=D"]
    code += ["MD=D+M"]*8
    code += ["@4096","D=D+A","@A3T_SYNTAX_CHAR","0;JMP","(A3T_SYNTAX_PLAIN)","@7680","D=A",
             "(A3T_SYNTAX_CHAR)","@2961","D=D+M","@2952"]
    return s.replace(anchor,"\n".join(code),1)

def gui_color_patch(s):
    anchor="(AG_VIEW_REC)\n";assert s.count(anchor)==1
    s=s.replace(anchor,anchor+_lex_call(3057,3058,3056,"AG_SYNTAX_READY","AG_BAD"),1)
    anchor="(AG_VIEW_POSITION)\n";assert s.count(anchor)==1
    code=["@3025","M=0","@9909","D=M","@AG_SYNTAX_COLOR_DONE","D;JEQ","@3058","D=M","@3062","D=D-M",
          "@5120","A=D+A","D=M","@6768","A=D+A","D=M","@3025","M=D","(AG_SYNTAX_COLOR_DONE)"]
    s=s.replace(anchor,anchor+"\n".join(code)+"\n",1)
    anchor="@AG_TEXT_GLYPH\nD=A\n@3080\nM=D\n@AG_SINGLE";assert s.count(anchor)==1
    s=s.replace(anchor,"@3025\nM=0\n"+anchor,1)
    anchor="@3025\nM=0\n@AG_GLYPH_LOADED";assert s.count(anchor)==1
    return s.replace(anchor,"@AG_GLYPH_LOADED",1)

def editor_plan_source():
    """Compute one guarded Enter plan before the app event overwrites work RAM.

    9911 last validated view caret, 9912 one-event plan-ready flag,
    9913 trusted shell continuation. The renderer's immutable source and
    staged tables remain live until the next serialized app event.
    """
    return """(EDITOR_PLAN_PREP)
@9905
D=M
@EDITOR_PLAN_RETURN
D;JEQ
@9909
D=M
@1
D=D-A
@EDITOR_PLAN_RETURN
D;JNE
@9698
D=M
@EDITOR_PLAN_RETURN
D;JEQ
// INDENT_PLAN requires classes for the exact prefix up to the caret.
@9911
D=M
@9761
M=D
@EDITOR_PLAN_PREFIX
D=A
@9762
M=D
@DOCUMENT_LEX
0;JMP
(EDITOR_PLAN_PREFIX)
@9763
D=M
@1
D=D-A
@EDITOR_PLAN_RETURN
D;JNE
@9907
D=M
@9809
M=D
@9911
D=M
@9810
M=D
@9703
D=M
@9811
M=D
@EDITOR_PLAN_DONE
D=A
@9812
M=D
@INDENT_PLAN
0;JMP
(EDITOR_PLAN_DONE)
@9813
D=M
@1
D=D-A
@EDITOR_PLAN_RETURN
D;JNE
@9912
M=1
(EDITOR_PLAN_RETURN)
@9913
A=M
0;JMP
// SYS40: pop plan field index 0..6, push read-only value. Never
// expose plan fields outside the current authorized Enter event.
(EDITOR_SYS_PLAN)
@EDITOR_SYS_PLAN_POP
D=A
@2816
M=D
@A3E_POP
0;JMP
(EDITOR_SYS_PLAN_POP)
@2817
D=M
@A3E_UI
D;JLT
@6
D=D-A
@A3E_UI
D;JGT
@9912
D=M
@EDITOR_SYS_PLAN_ZERO
D;JEQ
@2801
D=M
@1
D=D-A
@EDITOR_SYS_PLAN_ZERO
D;JNE
@2803
D=M
@10
D=D-A
@EDITOR_SYS_PLAN_ZERO
D;JNE
@2817
D=M
@9813
A=D+A
D=M
@EDITOR_SYS_PLAN_PUSH
0;JMP
(EDITOR_SYS_PLAN_ZERO)
D=0
(EDITOR_SYS_PLAN_PUSH)
@2817
M=D
@A3E_SYS_KIND_DONE
D=A
@2816
M=D
@A3E_PUSH
0;JMP
"""

def editor_vm_patch(s):
    """Expand only the experimental resident loader/API to SYS40."""
    old="(ATX3_CHECK_SYS)\n@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@7\n"
    assert s.count(old)==1
    s=s.replace(old,old.replace("@7\n","@8\n"),1)
    old="(A3E_SYS)\n"
    assert s.count(old)==1
    return s.replace(old,old+"@2811\nD=M\n@40\nD=D-A\n@EDITOR_SYS_PLAN\nD;JEQ\n",1)

def new_filename_fs(fs_source):
    """Reuse exact verified AtlasFS read dispatch for manifest/profile/app."""
    anchor="(SHELL_NAME_OK)\n";assert fs_source.count(anchor)==1
    fs_source=fs_source.replace(anchor,anchor+"""@9664
D=M
@6
D=D-A
@EDITOR_NEW_PACK
D;JNE
@235
D=M
@6776
D=D+A
@9914
M=D
@236
D=M
@9914
A=M
M=D
(EDITOR_NEW_PACK)
""",1)
    anchor="@SHELL_TYPE_CHAR\nD;JGT\n@3\nD=A\n@43"
    assert fs_source.count(anchor)==1
    fs_source=fs_source.replace(anchor,"""@SHELL_TYPE_CHAR
D;JGT
@9664
D=M
@6
D=D-A
@EDITOR_NEW_MANIFEST_LOOKUP
D;JEQ
(EDITOR_NEW_LOOKUP)
@3
D=A
@43""",1)
    return fs_source

def new_filename_run(run_source):
    anchor="(SHELL_RUN_START)\n";assert run_source.count(anchor)==1
    run_source=run_source.replace(anchor,anchor+"""@9664
D=M
@6
D=D-A
@EDITOR_NEW_MANIFEST_READ
D;JEQ
D=D-1
@EDITOR_NEW_PROFILE_READ
D;JEQ
""",1)
    return run_source

def new_filename_source():
    """NEW filename is deliberately a blank buffer, never a disk write."""
    def lookup(label,length,words,flag=None):
        code=[f"({label})"]
        if flag is not None:code.extend([f"@{flag}","D=A","@9664","M=D"])
        code += [f"@{length}","D=A","@93","M=D"]
        for a,w in enumerate(words+[0]*(8-len(words)),94):
            if w is None:continue
            if w:code += [f"@{w}","D=A",f"@{a}","M=D"]
            else:code += [f"@{a}","M=0"]
        return "\n".join(code+["@EDITOR_NEW_LOOKUP","0;JMP"])+"\n"
    return """(SHELL_NEW_USAGE)
@SHELL_INVALID_NAME
0;JMP
(SHELL_NEW)
@6
D=A
@9664
M=D
@4
D=A
@9665
M=D
@SHELL_FILE_COMMAND
0;JMP
(EDITOR_NEW_MANIFEST_LOOKUP)
@93
D=M
@6841
M=D
"""+lookup("EDITOR_NEW_MANIFEST_NAME",10,[0x4445,0x5449,0x524f,0x412e,0x4553])+"""(EDITOR_NEW_MANIFEST_READ)
@131
D=M
@12
D=D-A
@SHELL_SETUP_ERROR
D;JLT
@4099
D=M
@6840
M=D
D=D+M
@131
D=D-M
@SHELL_SETUP_ERROR
D;JNE
@EDITOR_NEW_DETECTED
D=A
@6843
M=D
@EXTENSION_DETECT
0;JMP
(EDITOR_NEW_DETECTED)
@6844
D=M
@1
D=D-A
@SHELL_SETUP_ERROR
D;JNE
@6845
D=M
@9915
M=D
@48
D=D+A
@94
M=D
"""+("MD=D+M\n"*8)+"""@76
D=D+A
@94
M=D
"""+lookup("EDITOR_NEW_PROFILE_LOOKUP",6,[None,0x412e,0x5053],7)+"""(EDITOR_NEW_PROFILE_READ)
@131
D=M
@20
D=D-A
@SHELL_SETUP_ERROR
D;JLT
@9915
D=M
@9675
M=D
@EDITOR_NEW_PROFILE_LOADED
D=A
@9676
M=D
@SETUP_LOAD
0;JMP
(EDITOR_NEW_PROFILE_LOADED)
@9677
D=M
@3
D=D-A
@SHELL_APP_QUARANTINE
D;JEQ
@9677
D=M
@1
D=D-A
@SHELL_SETUP_ERROR
D;JNE
"""+lookup("EDITOR_NEW_APP_LOOKUP",8,[0x4445,0x5449,0x412e,0x5854],1)

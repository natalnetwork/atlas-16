"""Generate banked ATX3 candidate from the tested isolated core.
All replacements use exact anchored source blocks; no implicit symbols.
Normal combined ROM still does not link this candidate by default.
"""
from pathlib import Path
import re,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass,second_pass
LOCAL={"work":256,"code1":2368,"loader":2784,"event":2800,"stack":2850,"bank":2914,"code0":14752}
STATE_BANKS=(208,209)
FRAME_BANKS=(210,211)
WP=16384
WINDOW=28672

def once(s,old,new):
    if s.count(old)!=1:raise ValueError("isolated ATX3 anchor drift: "+old[:100])
    return s.replace(old,new,1)

def replace_block(s,start,end,body):
    a=s.index(start);b=s.index(end,a+len(start))
    if s.count(start)!=1 or s.count(end)!=1:raise ValueError("nonunique ATX3 block")
    return s[:a]+body+s[b:]

def relocate(s,mapping):
    return re.sub(r"(?m)^@(\d+)$",lambda m:"@"+str(mapping.get(int(m.group(1)),int(m.group(1)))),s)

def call_select(ret):
    # D contains trusted desired bank selector, not bytecode data.
    return f"""@2916
M=D
@{ret}
D=A
@2915
M=D
@A3B_SELECT
0;JMP
({ret})
"""

def load_source():
    s=(ROOT/"Software/os/atx3_load.asm").read_text()
    s=once(s,"(ATX3_LOAD)\n@145\nM=0\n", """(ATX3_LOAD)
@145
M=0
@20
D=M
@2
D=D-A
@ATX3_BAD
D;JNE
""")
    s=replace_block(s,"(ATX3_VALIDATED)","(ATX3_OK)", """(ATX3_VALIDATED)
@146
D=M
D=D+M
@12
D=D+A
@148
M=D
@4096
D=A
@147
M=D
@14752
D=A
@151
M=D
(ATX3_COPY)
@148
D=M
@ATX3_OK
D;JEQ
@147
A=M
D=M
@151
A=M
M=D
@147
M=M+1
@151
MD=M+1
@16384
D=D-A
@A3B_COPY_NEXT
D;JNE
@2368
D=A
@151
M=D
(A3B_COPY_NEXT)
@148
M=M-1
@ATX3_COPY
0;JMP
""")
    return "// Banked profile: local split verified code, loader control2784..2793.\n"+relocate(s,{a:LOCAL["loader"]+a-144 for a in range(144,154)})

def event_source():
    s=(ROOT/"Software/os/atx3_event.asm").read_text()
    s=once(s,"(ATX3_EVENT)\n@164\nM=0\n", """(ATX3_EVENT)
@164
M=0
@20
D=M
@2
D=D-A
@A3B_CLASSIC
D;JNE
@BANK_CTRL
D=M
@2914
M=D
""")
    s=replace_block(s,"(A3E_SETUP)","@167\nM=0\n@181\nM=0", """(A3E_SETUP)
// Determine the inactive paired state/frame bank, local work state.
@166
D=M
@A3B_WORK1
D;JEQ
D=D-1
@A3E_FORMAT
D;JNE
@182
M=0
@A3B_COPY_SETUP
0;JMP
(A3B_WORK1)
@182
M=1
(A3B_COPY_SETUP)
@256
D=A
@173
M=D
@179
M=D
@28672
D=A
@186
M=D
@178
M=D
@6152
D=M
@64
D=D+A
@180
M=D
@161
D=M
@A3B_ZERO_LOOP
D;JEQ
// Read only the published state bank.
@166
D=M
@A3B_STATE_BANK_LITERAL
D=D+A
@16384
D=D+A
"""+call_select("A3B_ACTIVE_STATE_SELECTED")+"""(A3B_COPY_LOOP)
@180
D=M
@A3E_READY
D;JEQ
@178
A=M
D=M
@179
A=M
M=D
@178
M=M+1
@179
M=M+1
@180
M=M-1
@A3B_COPY_LOOP
0;JMP
(A3B_ZERO_LOOP)
@180
D=M
@A3E_READY
D;JEQ
@179
A=M
M=0
@179
M=M+1
@180
M=M-1
@A3B_ZERO_LOOP
0;JMP
(A3E_READY)
// All UI descriptor writes go to the inactive frame bank; state local.
@182
D=M
@210
D=D+A
"""+call_select("A3B_WORK_FRAME_SELECTED"))
    s=once(s,"@168\nD=M\n@168\nD=D+M\n@6156\nD=D+A\n@184\nM=D\n", """@168
D=M
@168
D=D+M
@12
D=D+A
@1632
D=D-A
@A3B_FETCH_OVERFLOW
D;JGE
@1632
D=D+A
@14752
D=D+A
@A3B_FETCH_ADDRESS
0;JMP
(A3B_FETCH_OVERFLOW)
@2368
D=D+A
(A3B_FETCH_ADDRESS)
@184
M=D
""")
    s=replace_block(s,"@166\nD=M\n@A3E_ACTION_BANK0","(A3E_ACTION_SCAN_SETUP)", """// Only published GUI frame, write-protected bank.
@166
D=M
@A3B_ACTION_BANK_VALID
D;JEQ
D=D-1
@A3E_FORMAT
D;JNE
(A3B_ACTION_BANK_VALID)
@166
D=M
@210
D=D+A
@16384
D=D+A
"""+call_select("A3B_ACTION_FRAME_SELECTED")+"""@28672
D=A
@185
M=D
// Defensive header bounds even if external storage has been corrupted.
@185
A=M
D=M
@A3E_FORMAT
D;JLT
@32
D=D-A
@A3E_FORMAT
D;JGT
@185
A=M
A=A+1
A=A+1
A=A+1
D=M
@2
D=D-A
@A3E_FORMAT
D;JNE
""")
    s=replace_block(s,"// Only now publish the inactive bank and mode.","(A3E_OK)", """// YIELD: copy the completed work state to the inactive state bank.
// Hardware bus fail-stop prevents subsequent publication if a write fails.
@182
D=M
@A3B_STATE_BANK_LITERAL
D=D+A
"""+call_select("A3B_WORK_STATE_SELECTED")+"""@256
D=A
@178
M=D
@28672
D=A
@179
M=D
@6152
D=M
@64
D=D+A
@180
M=D
(A3B_SAVE_STATE)
@180
D=M
@A3B_SAVED_STATE
D;JEQ
@178
A=M
D=M
@179
A=M
M=D
@178
M=M+1
@179
M=M+1
@180
M=M-1
@A3B_SAVE_STATE
0;JMP
(A3B_SAVED_STATE)
// Restore and verify saved bank before publishing selector and status.
@2914
D=M
"""+call_select("A3B_RESTORED_COMMIT")+"""@182
D=M
@166
M=D
@162
D=M
@165
M=D
@164
M=1
@A3B_RETURN_RAW
0;JMP
""")
    s=once(s,"(A3E_RETURN)\n@160\nA=M\n0;JMP\n", """(A3B_CLASSIC)
@2
D=A
@164
M=D
@A3B_RETURN_RAW
0;JMP
(A3E_RETURN)
// Common noncommit return restores saved selector. Failure to restore
// is a format/profile fault, never a successful event.
@2914
D=M
@BANK_CTRL
M=D
D=M
@2914
D=D-M
@A3B_RETURN_RAW
D;JEQ
@2
D=A
@164
M=D
(A3B_RETURN_RAW)
@160
A=M
0;JMP
(A3B_SELECT)
// Trusted select; compare readback before any window access.
@2916
D=M
@BANK_CTRL
M=D
D=M
@2916
D=D-M
@A3E_FORMAT
D;JNE
@2915
A=M
0;JMP
""")
    mapping={a:LOCAL["event"]+a-160 for a in range(160,210)}
    mapping.update({145:LOCAL["loader"]+1,4020:LOCAL["stack"]})
    mapping.update({a:LOCAL["code0"]+a-6144 for a in range(6144,6156)})
    return "// Banked profile, local work state256..2367, event2800..2849, stack2850..2913.\n"+relocate(s,mapping).replace("@A3B_STATE_BANK_LITERAL","@208")

def source():
    return load_source()+"\n"+event_source()

def assembled():
    src=["(RETURN)","@RETURN","0;JMP"]+source().splitlines()
    labels=first_pass(src);symbols=labels.copy();words=[int(w,2) for w in second_pass(src,symbols)]
    if labels!=symbols:raise ValueError("unresolved banked guest symbol")
    return words,labels
if __name__=="__main__":
    print(source(),end="")

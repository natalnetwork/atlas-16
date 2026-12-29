"""Opt-in native shell history + fixed, verified desktop app launch paths.
Only build the banked emulator candidate; the SDK0.11 flat ROM remains
unchanged. No host command execution, no direct disk write.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def once(source,old,new):
    if source.count(old)!=1:raise ValueError("desktop/history anchor drift: "+old[:100])
    return source.replace(old,new,1)
def patch(source):
    # Raw assembled source, before local peephole/tail compaction.
    source=once(source,"(SHELL_INIT)\n","(SHELL_INIT)\n"+''.join(f"@{a}\nM=0\n" for a in (14170,14171,14172,14460,14461,14462)))
    source=once(source,"(SHELL_START_OUTPUT)\n","(SHELL_START_OUTPUT)\n@14460\nD=M\n@WRITER_FONT_RETURN\nD;JNE\n@14172\nM=0\n@14461\nM=0\n@14462\nM=0\n")
    # Boot configuration marker is supplied only by the explicit emulator
    # boot adapter, consumed once and never an arbitrary physical RAM ABI.
    i=source.index("(SHELL_INIT)\n")
    a=source[:i];b=source[i:]
    marker="@155\nM=1\n@KEY_POLL\n0;JMP"
    if marker not in b:raise ValueError("boot marker anchor")
    b=b.replace(marker,"@155\nM=1\n@DESKTOP_AUTO_BOOT\n0;JMP",1)
    source=a+b
    # Only nonempty, nonoverflow, bounded submitted lines are recorded.
    anchor="@157\nD=M\n@SHELL_EMPTY\nD;JEQ\n"
    source=once(source,anchor,anchor+"@157\nD=M\n@24\nD=D-A\n@SHELL_TOO_LONG\nD;JGT\n@HISTORY_RECORD\n0;JMP\n(HISTORY_DISPATCH_RESUME)\n")
    anchor="// Also accept ASCII LF, CR and BS; unsupported special keys ignored.\n"
    source=once(source,anchor,anchor+"@25\nD=M\n@131\nD=D-A\n@HISTORY_UP\nD;JEQ\n@25\nD=M\n@133\nD=D-A\n@HISTORY_DOWN\nD;JEQ\n")
    # Cooperative draw dispatch (scheduler already waits for console ACK).
    anchor="@155\nD=M\n@17\nD=D-A\n@SHELL_BASIC_STREAM\nD;JEQ\n"
    source=once(source,anchor,anchor+"@155\nD=M\n@18\nD=D-A\n@HISTORY_DRAW\nD;JEQ\n")
    # Desktop click handling; existing X and Escape acknowledgement untouched.
    anchor="// All other regions are semantic events only, not hidden app launches.\n@KEY_POLL\n0;JMP"
    source=once(source,anchor,"@DESKTOP_LAUNCH_EVENT\n0;JMP")
    # Resume ONLY after confirmed TEXT, MOUNT or FONT; error responses
    # pass through SHELL_START_OUTPUT which clears pending/origin.
    anchor="(DESKTOP_CURSOR_TEXT_HIDDEN)\n@14051\nM=0\n"
    source=once(source,anchor,anchor+"@14461\nD=M\n@DESKTOP_LAUNCH_CONTINUE\nD;JNE\n")
    for label in ("SHELL_MOUNT_OK","SHELL_FONT_OK"):
        anchor=f"({label})\n"
        source=once(source,anchor,anchor+"@14461\nD=M\n@DESKTOP_LAUNCH_CONTINUE\nD;JNE\n")
    # A successful desktop-origin app close returns to the desktop.
    anchor="(SHELL_APP_DONE)\n"
    source=once(source,anchor,anchor+"@14462\nD=M\n@SHELL_DESKTOP\nD;JNE\n")
    anchor="(SHELL_DESKTOP)\n"
    source=once(source,anchor,anchor+"@14461\nM=0\n@14462\nM=0\n@157\nM=0\n@158\nM=0\n")
    # Font selection is a trusted application management operation, using a
    # finite reviewed font name, not a document-controlled file path.
    marker="{{APP_CURSOR_UPDATE}}" # already expanded by GUI source builder
    anchor="@14071\nD=M\n@KEY_POLL\nD;JEQ\n@2803\nM=D\n"
    source=once(source,anchor,"@14071\nD=M\n@KEY_POLL\nD;JEQ\n@9905\nD=M\n@2\nD=D-A\n@WRITER_FONT_POLL\nD;JEQ\n(WRITER_NORMAL_ACTION)\n@14071\nD=M\n@2803\nM=D\n")
    source=once(source,"(SHELL_APP_QUARANTINE)\n","(SHELL_APP_QUARANTINE)\n@14460\nM=0\n")
    return source+"\n"+(ROOT/"Software/os/shell_history.asm").read_text()+"\n"+launcher()
def launcher():
    src="""
(DESKTOP_AUTO_BOOT)
@14463
D=M
@14463
M=0
@23130
D=D-A
@KEY_POLL
D;JNE
@STORAGE_STATUS
D=M
@1
D=D&A
@KEY_POLL
D;JEQ
@5
D=A
@14461
M=D
@SHELL_MOUNT
0;JMP

(DESKTOP_LAUNCH_EVENT)
@14082
D=M
@2
D=D-A
@DESKTOP_EDITOR
D;JEQ
@14082
D=M
@3
D=D-A
@DESKTOP_WRITER
D;JEQ
@14082
D=M
@4
D=D-A
@DESKTOP_CALC
D;JEQ
@14082
D=M
@5
D=D-A
@DESKTOP_FILES
D;JEQ
@14082
D=M
@6
D=D-A
@DESKTOP_CALC
D;JEQ
@14082
D=M
@7
D=D-A
@SHELL_MODE_TEXT
D;JEQ
@14082
D=M
@8
D=D-A
@DESKTOP_FILES
D;JEQ
@14082
D=M
@9
D=D-A
@SHELL_MODE_TEXT
D;JEQ
@14082
D=M
@10
D=D-A
@DESKTOP_EDITOR
D;JEQ
@KEY_POLL
0;JMP
(DESKTOP_EDITOR)
D=1
@DESKTOP_LAUNCH_BEGIN
0;JMP
(DESKTOP_WRITER)
@2
D=A
@DESKTOP_LAUNCH_BEGIN
0;JMP
(DESKTOP_CALC)
@3
D=A
@DESKTOP_LAUNCH_BEGIN
0;JMP
(DESKTOP_FILES)
@4
D=A
(DESKTOP_LAUNCH_BEGIN)
@14461
M=D
@SHELL_MODE_TEXT
0;JMP

(DESKTOP_LAUNCH_CONTINUE)
// Called only after confirmed TEXT or a validated prerequisite.
@189
D=M
@1
D=D-A
@SHELL_MOUNT
D;JNE
@14461
D=M
@4
D=D-A
@DESKTOP_LAUNCH_DIR
D;JEQ
@3000
D=M
@1
D=D-A
@DESKTOP_LAUNCH_FONT
D;JNE
@14461
D=M
@5
D=D-A
@DESKTOP_AUTO_READY
D;JEQ
@14461
D=M
@1
D=D-A
@DESKTOP_LAUNCH_EDIT
D;JEQ
@14461
D=M
@2
D=D-A
@DESKTOP_LAUNCH_WRITER
D;JEQ
@14461
D=M
@3
D=D-A
@DESKTOP_LAUNCH_CALC
D;JEQ
@SHELL_INVALID_NAME
0;JMP
(DESKTOP_LAUNCH_DIR)
@14461
M=0
@SHELL_DIR
0;JMP
(DESKTOP_AUTO_READY)
@14461
M=0
@SHELL_FONT_OK
0;JMP
"""
    # Fill the normal command buffer's filename suffix. Existing RUNGUI
    # and FONT code sets the exact prefix-length and shared file mode;
    # normal verified directory/name/checksum/ATX/font paths are reused.
    def name(label,filename,prefix,target,app=False):
        code=[f"({label})"]
        if app:code+=["@14461","M=0","@14462","M=1"]
        for i,c in enumerate(filename,start=160+prefix):
            code += [f"@{ord(c)}","D=A",f"@{i}","M=D"]
        code += [f"@{prefix+len(filename)}","D=A","@157","M=D","@158","M=0",f"@{target}","0;JMP"]
        return "\n".join(code)+"\n"
    src+=name("DESKTOP_LAUNCH_FONT","ATLAS.FNT",5,"SHELL_FONT")
    src+=name("DESKTOP_LAUNCH_EDIT","EDIT.ATX",7,"SHELL_RUNGUI",True)
    src+=name("DESKTOP_LAUNCH_WRITER","WRITER.ATX",7,"SHELL_RUNGUI",True)
    src+=name("DESKTOP_LAUNCH_CALC","CALC.ATX",7,"SHELL_RUNGUI",True)
    src+="""
(WRITER_FONT_POLL)
@14071
D=M
@3
D=D-A
@WRITER_FONT_SANS
D;JEQ
@14071
D=M
@4
D=D-A
@WRITER_FONT_MONO
D;JEQ
@14071
D=M
@5
D=D-A
@WRITER_FONT_SERIF
D;JEQ
@WRITER_NORMAL_ACTION
0;JMP
(WRITER_FONT_RETURN)
// The previously committed pair is untouched. An invalid resource
// leaves the old font active; uncertain ownership goes to quarantine
// before reaching here. No shell text is posted over the Writer.
@14460
M=0
@9905
M=1
M=M+1
@9664
M=0
@157
M=0
@158
M=0
@24
D=M
@156
M=D
@13
D=A
@155
M=D
@KEY_POLL
0;JMP
"""
    for label,filename in (("WRITER_FONT_SANS","ATLAS.FNT"),("WRITER_FONT_MONO","MONO.FNT"),("WRITER_FONT_SERIF","SERIF.FNT")):
        code=name(label,filename,5,"SHELL_FONT")
        src+=code.replace(f"({label})\n",f"({label})\n@14460\nM=1\n",1)
    return src

def browser_patch(html):
    """Read-only convenience for the separate HTML command input. The
    history belongs to guest RAM, not to an independent host history."""
    html=html.replace("Banked ROM experiment (functional model; not released)","Runtime 0.18 (SDK 0.12 banked emulator preview)")
    html=html.replace("DESKTOP-Symbole bleiben Auswahlereignisse.","DESKTOP: Editor, Writer und Calc per Klick starten. Files öffnet DIR in TEXT, Terminal kehrt zu TEXT zurück. Beim App-Start vom Desktop werden die eingebundenen Ressourcen bei Bedarf automatisch geladen. ↑/↓: acht native Shell-Befehle, vor Enter editierbar.")
    html=html.replace("['—','Fenster schließen','BASIC','Python','C','File','Tools','System','Disk','Terminal','BASIC-Symbol']","['—','Fenster schließen','Editor','Writer','Calc','Files','Calc','Terminal','Files','Terminal','Editor']")
    anchor='$("send").onclick=send;$("command").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();send();}};'
    repl=r'''let commandBrowse=0,commandDraft="";
function historyInput(delta){
 const count=cpu.mem[14170],head=cpu.mem[14171];
 if(count<1||count>8||head>7||cpu.mem[155]!==1||cpu.mem[14051])return;
 const next=Math.max(0,Math.min(count,commandBrowse+delta));
 if(next===commandBrowse)return;
 if(commandBrowse===0)commandDraft=$("command").value;
 commandBrowse=next;
 if(next===0){$("command").value=commandDraft;return;}
 const slot=(head-next)&7,base=slot<5?14328+slot*25:13625+(slot-5)*25;
 const len=cpu.mem[base];
 if(len<1||len>24)return;
 const data=Array.from(cpu.mem.slice(base+1,base+1+len));
 if(data.some(c=>c<32||c>126))return;
 $("command").value=String.fromCharCode(...data);
}
$("send").onclick=send;$("command").onkeydown=e=>{
 if(e.key==="Enter"){e.preventDefault();send();}
 else if(e.key==="ArrowUp"||e.key==="ArrowDown"){e.preventDefault();historyInput(e.key==="ArrowUp"?1:-1);}
};'''
    html=once(html,anchor,repl)
    html=once(html,'$("command").value="";running=true;update();','$("command").value="";commandBrowse=0;commandDraft="";running=true;update();')
    # Reset is defined before history state but invoked only after scripts initialize.
    html=once(html,'function reset(){running=false;queue=[];','function reset(){commandBrowse=0;commandDraft="";running=false;queue=[];')
    html=once(html,'function send(){if($("send").disabled)return;','function send(){if($("send").disabled)return;if(cpu.mem[157]){$("error").textContent="Gast-Eingabe bereits belegt; bitte am Bildschirm mit Rücktaste bearbeiten.";return;}')
    html=once(html,'$("send").disabled=!!queue.length||!!keyPhase||cpu.mem[155]!==1;','$("send").disabled=!!queue.length||!!keyPhase||cpu.mem[155]!==1||!!cpu.mem[14051];')
    html=html.replace('placeholder="MOUNT / FONT ATLAS.FNT"','placeholder="DESKTOP (↑/↓ Verlauf)"')
    # Config is a boot-side emulator adapter, not a physical storage service.
    config=(ROOT/"Software/simulator/atlas_boot_config.js").read_text()
    html=once(html,'$("send").onclick=send;',config+'\n$("send").onclick=send;')
    html=once(html,'cpu.setDisk(diskBytes);$("error").textContent=""','cpu.setDisk(diskBytes);applyAtlasBootConfig();$("error").textContent=""')
    html=once(html,'diskBytes=new Uint8Array(await f.arrayBuffer());$("diskname").textContent','diskBytes=new Uint8Array(await f.arrayBuffer());atlasDiskName=f.name;atlasDiskExplicit=true;$("diskname").textContent')
    html=once(html,'<div id="error" class="error" aria-live="polite"></div>','<div class="controls"><label>ATLAS.CONF (startet neu) <input id="atlasConfFile" type="file" accept=".conf,text/plain"></label><span id="atlasConfStatus" class="muted"></span></div><div id="error" class="error" aria-live="polite"></div>')
    return html

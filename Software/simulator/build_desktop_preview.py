#!/usr/bin/env python3
"""Build standalone native functional desktop preview from actual linked ROM."""
import argparse,base64,json,re,tempfile,hashlib,html
from pathlib import Path
from build_plus import ROOT,build_boot

def build(font,output,sdk_image=None,font_license=None):
    here=Path(__file__).parent
    template=(here/"Atlas-16-OS-Runtime-0.8-Exchange.html").read_text()
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
                   desktop_compact=True,sound_test=True,monitor_import=True)
        rom=(Path(td)/"atlas_boot.hex").read_bytes()
        words=[int(line,16) for line in rom.splitlines()]
        reference=(Path(td)/"Atlas16-Desktop-Shell-Reference-720p.png").read_bytes()
    template,n=re.subn(r'const ROM=\[[\d,]+\];','const ROM='+json.dumps(words,separators=(',',':'))+';',template,count=1);assert n==1
    font_rom=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(font_rom)==8192
    template,n=re.subn(r'const TEXTFONT=Uint8Array.from\(atob\("[A-Za-z0-9+/=]+"\),c=>c.charCodeAt\(0\)\);',
                       'const TEXTFONT='+json.dumps(font_rom,separators=(',',':'))+';',template,count=1);assert n==1
    template=template.replace('</script><script>\nconst ROM=','</script><script>\n'+(here/"native_desktop_core.js").read_text()+'\n</script><script>\nconst ROM=',1)
    template=template.replace('new AtlasTextRuntime.AtlasTextCPU(true)','new AtlasDesktopRuntime.AtlasDesktopCPU(true)')
    template=template.replace('AtlasTextRuntime.render(cpu,TEXTFONT,pixels.data)','AtlasDesktopRuntime.render(cpu,TEXTFONT,pixels.data)')
    template=template.replace('width="854" height="480"','width="1280" height="720"').replace('ctx.createImageData(854,480)','ctx.createImageData(1280,720)')
    template=template.replace('854*factor/dpr','1280*factor/dpr').replace('480*factor/dpr','720*factor/dpr').replace('dpr/854','dpr/1280').replace('dpr/480','dpr/720')
    template=template.replace('main{max-width:1380px}','main{max-width:1800px}').replace('max-width:874px','max-width:1300px').replace('canvas{width:854px','canvas{width:1280px').replace('@media(max-width:1320px)','@media(max-width:1700px)')
    if sdk_image:
        disk=Path(sdk_image).read_bytes()
        assert len(disk)%512==0 and disk.startswith(b"ATFS")
        replacement=base64.b64encode(disk).decode("ascii")
        template,n=re.subn(r'(const DEMO=Uint8Array.from\(atob\(")[A-Za-z0-9+/=]+(")',lambda m:m.group(1)+replacement+m.group(2),template,count=1);assert n==1
        template=template.replace("Demo-Abbild (nur lesen)","SDK02.IMG (eingebaut, nur lesen)").replace("Demo laden","SDK02 laden")
    template=template.replace('AtlasOS Exchange Runtime 0.8','AtlasOS Desktop Runtime 0.9 Preview')
    template=template.replace('value="200000"','value="500000"')
    template=template.replace('placeholder="Monitor: PUTHEX 002A"','placeholder="DESKTOP"')
    template=template.replace('MOUNT\nDIR\nMORE\nTYPE A.TXT','DESKTOP\nMOUNT\nDIR\nMORE\nTYPE A.TXT')
    if sdk_image:
        template=template.replace("DESKTOP\nMOUNT\nDIR\nMORE\nTYPE A.TXT\nRUN HELLO.ATX\nRUN COUNT.ATX\nRUN API.ATX","DESKTOP\nMOUNT\nDIR\nRUN LOOPDEMO.ATX\nRUN NUMDEMO.ATX\nRUN JACK.ATX\nRUN HELLO.ATX")
    template=template.replace('e.key==="Enter"?128:', 'e.key==="Escape"?140:e.key==="Enter"?128:')
    template=template.replace('reset();requestAnimationFrame(frame);','''// Mouse events update the native mouse registers. Guest code performs all hit testing.
function desktopPoint(e,connected){
  if(!cpu.graphics)return;
  const r=$("screen").getBoundingClientRect();
  const x=Math.floor((e.clientX-r.left)*854/r.width),y=Math.floor((e.clientY-r.top)*480/r.height);
  cpu.setPointer(x,y,(e.buttons&1)|((e.buttons&2)?2:0),connected);
}
$("screen").addEventListener("pointermove",e=>desktopPoint(e,true));
$("screen").addEventListener("pointerdown",e=>{if(cpu.graphics){e.preventDefault();$("screen").focus();$("screen").setPointerCapture(e.pointerId);desktopPoint(e,true);}});
$("screen").addEventListener("pointerup",e=>{desktopPoint(e,true);if($("screen").hasPointerCapture(e.pointerId))$("screen").releasePointerCapture(e.pointerId);});
$("screen").addEventListener("pointerleave",e=>desktopPoint(e,false));
$("screen").addEventListener("pointercancel",e=>desktopPoint(e,false));
window.addEventListener("blur",()=>cpu.setPointer(427,240,0,false));
reset();requestAnimationFrame(frame);''')
    template=template.replace('<section class="panel" id="terminalPanel">','<section class="panel" id="terminalPanel"><p class="muted">Desktop-Test: Start → DESKTOP, Maus bewegen; X oben rechts oder Esc kehrt zum Textmodus zurück. Symbole melden Auswahl, öffnen noch keine Anwendungen.</p>',1)
    template=template.replace('<dt>CLI-Zustand</dt>','<dt>Desktop-Auswahl</dt><dd id="pointerEvent">—</dd><dt>CLI-Zustand</dt>',1)
    template=template.replace('$("commands").textContent=String(cpu.mem[187]);', """$("commands").textContent=String(cpu.mem[187]);$("pointerEvent").textContent=cpu.mem[14083]?(['—','Fenster schließen','BASIC','Python','C','File','Tools','System','Disk','Terminal','BASIC-Symbol'][cpu.mem[14082]]||'—')+" · "+cpu.mem[14083]:"—";""",1)
    template=re.sub(r'Starte Hack\+, dann MOUNT\..*?Die unveränderten Classic-Runtimes bleiben separat\.', 'DESKTOP startet den tatsächlichen Gast-Desktop. X oder Esc kehrt in den Textmodus zurück. BASIC, Python, C und die übrigen Symbole erzeugen bisher Auswahlereignisse, keine geöffneten Anwendungen. Textmodus 1280×720 mit 106×34 Zellen (12×21). Grafikmodus 854×480 RGB332, auf 720p abgebildet. Nur funktionales Modell; kein FPGA-Timing, kein Audio und kein Netzwerk.',template,count=1)
    text_license=html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text())
    font_details='<details class="muted"><summary>Textfont: Liberation Mono Bold (OFL 1.1)</summary><pre style="white-space:pre-wrap">'+text_license+'</pre></details>'
    if font_license:
        font_details+='<details class="muted"><summary>Desktopfont: GNU FreeSans, Lizenz und Herkunft</summary><pre style="white-space:pre-wrap">'+html.escape(Path(font_license).read_text())+'</pre><p>Quellfont: Debian fonts-freefont-ttf_20120503-10_all.deb; GNU FreeFont Projekt: https://savannah.gnu.org/projects/freefont/</p></details>'
    template,n=re.subn(r'<details class="muted"><summary>Font: Atlas Text 8×14,.*?</details>',lambda _:font_details,template,count=1,flags=re.S);assert n==1
    template=template.replace('</main><script>','<details class="muted"><summary>Desktop-Vorschau: echtes ROM, funktionales Geräte-Modell</summary><p>Native 1280×720 Ausgabe mit 854×480 RGB332-Framebuffer beziehungsweise 106×34 Textzellen. Keine FPGA-Timing-, Audio-, Ethernet- oder USB-Abnahme.</p></details></main><script>',1)
    output.write_text(template)
    output.with_suffix(".reference.png").write_bytes(reference)
    print("ROM words",len(words),"SHA256",hashlib.sha256(rom).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--font",type=Path,required=True);p.add_argument("--sdk-image",type=Path);p.add_argument("--font-license",type=Path);p.add_argument("output",type=Path);a=p.parse_args();build(a.font,a.output,a.sdk_image,a.font_license)

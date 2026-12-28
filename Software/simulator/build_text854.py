#!/usr/bin/env python3
"""Separate offline native AtlasOS text-mode Runtime 0.5; old versions intact."""
import argparse,base64,json,re,tempfile,html
from pathlib import Path
from build_plus import build,ROOT,build_boot

def build_text(fullscreen=False,monitor=False,monitor_symbols=False,monitor_import=False):
    monitor_symbols=monitor_symbols or monitor_import
    monitor=monitor or monitor_symbols
    fullscreen=fullscreen or monitor
    here=Path(__file__).parent
    template=build(api=True)
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,text854=True,monitor=monitor,monitor_symbols=monitor_symbols,monitor_import=monitor_import)
        words=[int(line,16) for line in (Path(td)/'atlas_boot.hex').read_text().splitlines()]
    font=bytes.fromhex((ROOT/'Hardware/experimental/atlas_text8x14.hex').read_text())
    assert len(font)==4096
    template,n=re.subn(r'const ROM=\[[\d,]+\];','const ROM='+json.dumps(words,separators=(',',':'))+';',template,count=1);assert n==1
    template=template.replace('AtlasOS API Runtime 0.4','AtlasOS Text Runtime 0.5')
    template=template.replace('width="512" height="256"','width="854" height="480"').replace('ctx.createImageData(512,256)','ctx.createImageData(854,480)')
    template=template.replace('<option value="classic">Classic</option>','')
    template=template.replace('cpu=new AtlasPlusRuntime.AtlasPlusCPU($("mode").value==="plus");','cpu=new AtlasTextRuntime.AtlasTextCPU(true);')
    old=re.search(r'function draw\(force=false\)\{.*?\}\nconst hx=',template,re.S);assert old
    template=template[:old.start()]+('const TEXTFONT=Uint8Array.from(atob("'+base64.b64encode(font).decode()+'"),c=>c.charCodeAt(0));\n'+
      'function draw(force=false){if(!force&&!cpu.dirty)return;AtlasTextRuntime.render(cpu,TEXTFONT,pixels.data);ctx.putImageData(pixels,0,0);cpu.dirty=false;}\nconst hx=')+template[old.end():]
    # TEXTFONT is defined before reset; preserve old script as exact unchanged core.
    template=template.replace('</script><script>\nconst ROM=','</script><script>\n'+(here/'text854_core.js').read_text()+'\n</script><script>\nconst ROM=',1)
    template=template.replace('Classic unterstützt die Konsole, aber kein erweitertes Dateisystem. Farben, Sound, DMA-Arbitrierung und reale DDR-Latenz sind nicht modelliert.',
      'Textmodus 854×480 mit 106×34 Zeichen, 8×14 Terminus-Bitmap und Gelb auf Dunkelblau. Dieses separate Hack+-Profil verwendet die native Textkonsole; echte FPGA-Taktung, Grafikmodus, Sound und DDR-Latenz sind nicht modelliert. Die unveränderten Classic-Runtimes bleiben separat.')
    template=template.replace('Offline · Nur lesendes AtlasFS · Kein FPGA-Timing','Offline · 106×34 · AtlasFS nur lesen · Kein FPGA-Timing')
    license_text=html.escape((ROOT/'Software/fonts/Terminus-OFL.txt').read_text())
    template=template.replace('</main><script>','<details class="muted"><summary>Font: Atlas Text 8×14, aus Terminus Font 4.48 (OFL 1.1)</summary><pre style="white-space:pre-wrap">'+license_text+'</pre></details></main><script>',1)
    if fullscreen:
        css="""/* 854x480 preview at native/integer sizes in fullscreen */
#terminalPanel:fullscreen,#terminalPanel.fullscreen-fallback{display:flex;flex-direction:column;align-items:safe center;justify-content:safe center;overflow:auto;background:#000;padding:8px;box-sizing:border-box;width:100%;height:100%;}
#terminalPanel.fullscreen-fallback{position:fixed;inset:0;z-index:10000;}
#terminalPanel:fullscreen .screen,#terminalPanel.fullscreen-fallback .screen{border:0;border-radius:0;overflow:visible;flex:none;box-shadow:none;max-width:none;}
#terminalPanel:fullscreen canvas,#terminalPanel.fullscreen-fallback canvas{max-width:none;image-rendering:pixelated;}
#terminalPanel:fullscreen .controls,#terminalPanel.fullscreen-fallback .controls{justify-content:center;flex:none;}
#terminalPanel:fullscreen p.muted,#terminalPanel.fullscreen-fallback p.muted{display:none;}
"""
        template=template.replace('</style>',css+'</style>',1)
        template=template.replace('AtlasOS Text Runtime 0.5','AtlasOS Text Runtime 0.5.1')
        template=template.replace('<section class="panel"><div class="screen">','<section class="panel" id="terminalPanel"><div class="screen">',1)
        template=template.replace('<button id="reset">Reset</button>','<button id="reset">Reset</button><button id="fullscreen">Vollbild</button><span id="pixelScale" class="muted"></span>',1)
        template=template.replace('</script></body></html>','</script><script>\n'+(here/'fullscreen.js').read_text()+'\n</script></body></html>')
    if monitor:
        template=template.replace("AtlasOS Text Runtime 0.5.1","AtlasOS Monitor Runtime 0.6")
        template=template.replace("AtlasPython: RUN API.ATX","Monitor: ASM D=M+1;JGT")
        template=template.replace("RUN API.ATX\nHELP","RUN API.ATX\nHELP\n\nMONITOR\nASM @42\nDISASM FDD1\nPUT @42\nPUT D=A\nLIST 1\nLEN\nCLR")
        template=template.replace('<dt>Befehle</dt>','<dt>Monitor-Wörter (max. 128)</dt><dd id="monwords">0</dd><dt>Befehle</dt>')
        template=template.replace('$("commands").textContent=String(cpu.mem[187]);','$("commands").textContent=String(cpu.mem[187]);$("monwords").textContent=String(cpu.mem[14140]);')
        template=template.replace("Das Eingabefeld sendet einzelne Tastendrücke","Der Monitor bearbeitet nur einen privaten Programmpuffer; Ausführung und Dateispeicherung sind noch nicht freigegeben. Das Eingabefeld sendet einzelne Tastendrücke")
    if monitor_symbols:
        template=template.replace("AtlasOS Monitor Runtime 0.6","AtlasOS Symbol Runtime 0.7")
        template=template.replace("Monitor: ASM D=M+1;JGT","Monitor: PUT @EXIT")
        template=template.replace("PUT @42\nPUT D=A\nLIST 1\nLEN\nCLR","PUT @EXIT\nLIST 0\nPUT 0;JMP\nLABEL EXIT\nLIST 0\nLEN\nCLR")
        template=template.replace('<dt>Monitor-Wörter (max. 128)</dt>','<dt>Labels (max. 16)</dt><dd id="monsymbols">0</dd><dt>Monitor-Wörter (max. 128)</dt>')
        template=template.replace('$("monwords").textContent=String(cpu.mem[14140]);','$("monwords").textContent=String(cpu.mem[14140]);$("monsymbols").textContent=String(cpu.mem[14143]);')
        template=template.replace("Der Monitor bearbeitet nur einen privaten Programmpuffer;","Der Monitor unterstützt benannte Labels und spätere Auflösung von Vorwärtsreferenzen, jedoch nur in einem privaten Programmpuffer;")
        template=template.replace('</script><script>\nconst ROM=','</script><script>\n'+(here/'monitor_export.js').read_text()+'\n</script><script>\nconst ROM=',1)
        template=template.replace('<button id="send">Tippen &amp; Enter</button>','<button id="send">Tippen &amp; Enter</button><button id="exportHack" disabled title="Nur vollständig aufgelöste Wörter">.hack exportieren</button>',1)
        template=template.replace('$("send").disabled=!!queue.length||!!keyPhase||cpu.mem[155]!==1;','$("send").disabled=!!queue.length||!!keyPhase||cpu.mem[155]!==1;$("exportHack").disabled=$("send").disabled||!AtlasMonitorExport.valid(cpu.mem);',1)
        template=template.replace('$("send").onclick=send;','$("exportHack").onclick=()=>{if(queue.length||keyPhase||cpu.mem[155]!==1)return;try{const text=AtlasMonitorExport.makeHackFile(cpu.mem);const url=URL.createObjectURL(new Blob([text],{type:"text/plain"}));const a=document.createElement("a");a.href=url;a.download="atlas16-monitor.hack";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){$("error").textContent=e.message;}};$("send").onclick=send;',1)
        template=template.replace("Ausführung und Dateispeicherung sind noch nicht freigegeben.","Aufgelöste Wörter können als klassische .hack-Datei exportiert werden; direkte Ausführung und Gast-Dateisystem-Schreibzugriff bleiben gesperrt.",1)
    if monitor_import:
        template=template.replace("AtlasOS Symbol Runtime 0.7","AtlasOS Exchange Runtime 0.8")
        exchange_css="""main{max-width:1380px}.layout{grid-template-columns:minmax(0,1fr) 360px;align-items:start}
#terminalPanel:not(:fullscreen):not(.fullscreen-fallback) .screen{max-width:874px;margin:auto}
#terminalPanel:not(:fullscreen):not(.fullscreen-fallback) canvas{width:854px;max-width:100%;height:auto}
@media(max-width:1320px){.layout{grid-template-columns:1fr}}
"""
        template=template.replace('</style>',exchange_css+'</style>',1)
        template=template.replace("Monitor: PUT @EXIT","Monitor: PUTHEX 002A")
        template=template.replace('<h2>AtlasFS-Abbild</h2>','<h2>.hack importieren</h2><p class="muted">Nur bei leerem Programm- und Markenpuffer (ggf. vorher exportieren und CLR eingeben). Die Datei wird vollständig geprüft, danach sendet der Browser native PUTHEX-Befehle.</p><div class="controls"><input type="file" id="importHackFile" accept=".hack,text/plain" aria-label=".hack-Datei auswählen"><button id="importHack" disabled>Importieren</button><button id="importCancel" disabled>Abbrechen</button></div><p id="importStatus" class="muted" aria-live="polite"></p><h2>AtlasFS-Abbild</h2>',1)
        template=template.replace('</script><script>\nconst ROM=','</script><script>\n'+(here/'monitor_import.js').read_text()+'\n</script><script>\nconst ROM=',1)
        template=template.replace('let cpu,running=false,diskBytes=DEMO,queue=[],keyPhase=0,oldKeyCount=0,last=0;','let cpu,running=false,diskBytes=DEMO,queue=[],keyPhase=0,oldKeyCount=0,last=0;let importActive=false,importCancelled=false;',1)
        template=template.replace('$("exportHack").disabled=$("send").disabled||!AtlasMonitorExport.valid(cpu.mem);','$("exportHack").disabled=$("send").disabled||!AtlasMonitorExport.valid(cpu.mem);updateMonitorImportControls();',1)
        template=template.replace('$("screen").onkeydown=e=>{let k=','$("screen").onkeydown=e=>{if(importActive){e.preventDefault();return;}let k=',1)
        template=template.replace('$("screen").onkeyup=e=>{if(keyCode','$("screen").onkeyup=e=>{if(importActive){e.preventDefault();return;}if(keyCode',1)
        template=template.replace('reset();requestAnimationFrame(frame);',(here/'monitor_import_ui.js').read_text()+'\nreset();requestAnimationFrame(frame);',1)
    return template
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');p.add_argument('--fullscreen',action='store_true');p.add_argument('--monitor',action='store_true');p.add_argument('--monitor-symbols',action='store_true');p.add_argument('--monitor-import',action='store_true');a=p.parse_args();out=Path(__file__).with_name('Atlas-16-OS-Runtime-0.8-Exchange.html' if a.monitor_import else 'Atlas-16-OS-Runtime-0.7-Symbols.html' if a.monitor_symbols else 'Atlas-16-OS-Runtime-0.6-Monitor.html' if a.monitor else 'Atlas-16-OS-Runtime-0.5.1.html' if a.fullscreen else 'Atlas-16-OS-Runtime-0.5.html');rendered=build_text(a.fullscreen,a.monitor,a.monitor_symbols,a.monitor_import)
 if a.check:
  if out.read_text()!=rendered:raise SystemExit('runtime 0.5 differs')
 else:out.write_text(rendered)

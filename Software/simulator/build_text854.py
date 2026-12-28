#!/usr/bin/env python3
"""Separate offline native AtlasOS text-mode Runtime 0.5; old versions intact."""
import argparse,base64,json,re,tempfile,html
from pathlib import Path
from build_plus import build,ROOT,build_boot

def build_text():
    here=Path(__file__).parent
    template=build(api=True)
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,text854=True)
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
    return template
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args();out=Path(__file__).with_name('Atlas-16-OS-Runtime-0.5.html');rendered=build_text()
 if a.check:
  if out.read_text()!=rendered:raise SystemExit('runtime 0.5 differs')
 else:out.write_text(rendered)

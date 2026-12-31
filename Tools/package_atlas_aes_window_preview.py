"""Standalone offline browser fixture executing the actual Window ROM."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atlas_aes_window import SOURCE
from test_atlas_aes_window_chrome import CHROME
def build(font,out):
    src=['(RETURN)','@RETURN','0;JMP']+SOURCE.read_text().splitlines()+CHROME.read_text().splitlines()
    for f in ('atx3_gui_font.asm','graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_glyph.asm','graphics_native_present.asm'):
        src+=(ROOT/'Software/os'/f).read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    data=encode_font(import_font(font,size=14,codepoints=range(32,127)));words=struct.unpack(f'<{len(data)//2}H',data)
    select={k:labels[k] for k in ('RETURN','AES_WINDOW_CALL','AES_WINDOW_CHROME_DRAW','GFX_NATIVE_FILL','GFX_NATIVE_PRESENT','ATX3_FONT_LOAD')}
    code='const WINDOW_ROM='+json.dumps(rom,separators=(',',':'))+';const WINDOW_LABELS='+json.dumps(select,separators=(',',':'))+';const WINDOW_FONT='+json.dumps(words,separators=(',',':'))+';'
    scripts=[(ROOT/'Software/simulator'/p).read_text() for p in ('plus_core.js','text854_core.js','native_desktop_core.js','atlas_aes_window_preview.js')]
    html='''<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Atlas16 Window · nativer Prüfstand</title><style>body{background:#152c32;color:#e3edf2;font:16px system-ui;margin:16px}main{max-width:1280px;margin:auto}h1{font-size:1.35rem;margin:0 0 8px}p{margin:8px 0}canvas{display:block;width:100%;height:auto;image-rendering:pixelated;box-shadow:0 1px 5px #111;cursor:default}section{display:flex;gap:18px;flex-wrap:wrap;align-items:center;margin:10px 0}button{padding:7px 12px}small{color:#bacbd2}</style></head><body><main><h1>Atlas16 · Window-Prüfstand</h1><p>Schließen, maximieren und wiederherstellen über die nativen Titelbuttons.</p><section><button id="new">Neues Fenster</button><label><input id="closable" type="checkbox" checked> Closable</label><label><input id="maximizable" type="checkbox" checked> Maximizable</label><span id="status"></span></section><canvas id="screen" width="854" height="480"></canvas><p><small>Isolierter PC-Prüfstand mit echtem Hack+-ROM. Noch keine AtlasEdit-/Writer-/Calc-Fensterintegration, keine Dateizugriffe oder Hardwarefreigabe. Die Kontrollkästchen liefern Testeingaben; die native Objekttabelle entscheidet über Eigenschaften, Größen und Aktionen.</small></p></main>'''
    html+='\n'.join('<script>'+s+'</script>' for s in [*scripts[:3],code,scripts[3]])+'</body></html>'
    out.write_text(html)
    print('PASS preview',len(rom),'ROM words',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.font,a.out)

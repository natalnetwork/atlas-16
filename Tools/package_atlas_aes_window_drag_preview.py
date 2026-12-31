"""Standalone offline browser native Window drag fixture."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlas_aes_window_drag import source
from atlas_aes_window_drag_chrome import chrome_source,outline
def build(font,out,listing=None,transport=False):
    if transport:
        from atlas_aes_window_transport import source as transport_source
        guest=transport_source()
    else:guest=source()
    src=['(RETURN)','@RETURN','0;JMP']+guest.splitlines()+chrome_source().splitlines()+outline().splitlines()
    for f in ('atx3_gui_font.asm','graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_glyph.asm','graphics_native_present.asm'):
        src+=(ROOT/'Software/os'/f).read_text().splitlines()
    if listing:listing.write_text('\n'.join(src)+'\n')
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    data=encode_font(import_font(font,size=14,codepoints=range(32,127)));words=struct.unpack(f'<{len(data)//2}H',data)
    select={k:labels[k] for k in ('RETURN','AES_WINDOW_CALL','AES_WINDOW_CHROME_DRAW','AES_WINDOW_DRAG_OUTLINE','GFX_NATIVE_FILL','GFX_NATIVE_PRESENT','ATX3_FONT_LOAD')}
    if transport:
        select.update({k:labels[k] for k in ('AES_WINDOW_BANK_INIT','AES_WINDOW_BANK_CALL')})
    code='const WINDOW_ROM='+json.dumps(rom,separators=(',',':'))+';const WINDOW_LABELS='+json.dumps(select,separators=(',',':'))+';const WINDOW_FONT='+json.dumps(words,separators=(',',':'))+';'
    scripts=[(ROOT/'Software/simulator'/p).read_text() for p in ('plus_core.js','text854_core.js','native_desktop_core.js','atlas_aes_window_drag_preview.js')]
    html='''<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Atlas16 Window · nativer Drag-Prüfstand</title><style>body{background:#152c32;color:#e3edf2;font:15px system-ui;margin:12px}main{max-width:1280px;margin:auto}h1{font-size:1.35rem;margin:0 0 6px}p{margin:6px 0}canvas{display:block;width:100%;height:auto;image-rendering:pixelated;box-shadow:0 1px 5px #111;cursor:default;touch-action:none;user-select:none}section{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin:8px 0}button{padding:5px 9px}input[type=number]{width:65px}small{color:#bacbd2}</style></head><body><main><h1>Atlas16 · Window-Prüfstand AES2b</h1><p>Titelleiste ziehen; die vier Ränder/Ecken greifen. Gelber nativer Umriss = Vorschau. Erst beim Loslassen übernimmt das ROM die Geometrie. Esc bricht ab.</p><section><button id="new">Neues Fenster</button><label><input id="closable" type="checkbox" checked> Closable</label><label><input id="maximizable" type="checkbox" checked> Maximizable</label><label><input id="movable" type="checkbox" checked> Movable</label><label><input id="resizable" type="checkbox" checked> Resizable</label></section><section><label>MinWidth <input id="minw" type="number" min="72" max="854"></label><label>MinHeight <input id="minh" type="number" min="48" max="428"></label><button id="setmin">Minima setzen</button><label>X <input id="x" type="number"></label><label>Y <input id="y" type="number"></label><label>W <input id="w" type="number"></label><label>H <input id="h" type="number"></label><button id="setrect">Geometrie setzen</button></section><p id="status"></p><canvas id="screen" width="854" height="480"></canvas><p><small>Isolierter PC-Prüfstand mit echtem Hack+-ROM. Die äußeren Bedienelemente liefern Testeingaben; der Gast verwaltet Window, Mindestgrößen, Pointer-Capture, Geometrie, Titelbuttons und Pixel. Noch keine AtlasEdit-/Writer-/Calc-Fensterintegration oder physische Abnahme.</small></p></main>'''
    if transport:
        script=scripts[3]
        assert script.count('run("AES_WINDOW_CALL")')==1 and script.count('cpu.mem[13722]=2;create();')==1
        script=script.replace('run("AES_WINDOW_CALL")','run("AES_WINDOW_BANK_CALL")').replace('cpu.mem[13722]=2;create();','cpu.mem[13722]=2;run("AES_WINDOW_BANK_INIT");if(cpu.mem[41]!==1)throw Error("Native bank init");create();')
        script=script.replace('capture:cap(),cycles:','capture:cap(),dataStore:{ready:cpu.mem[148],active:cpu.mem[149],selector:cpu.bank|(cpu.protect?16384:0),words:Array.from({length:67},(_,i)=>cpu.word((220+cpu.mem[149])*4096+i))},cycles:')
        scripts[3]=script
        html=html.replace('Window-Prüfstand AES2b','Window-Prüfstand AES2c (geschützte Tabelle)').replace('Isolierter PC-Prüfstand mit echtem Hack+-ROM.','Isolierter PC-Prüfstand mit echtem Hack+-ROM und geprüftem dualen Objekt-Tabellenbankwechsel.')
    html+='\n'.join('<script>'+s+'</script>' for s in [*scripts[:3],code,scripts[3]])+'</body></html>'
    out.write_text(html);print('PASS drag preview',len(rom),'ROM words',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('out',type=Path);p.add_argument('--listing',type=Path);p.add_argument('--transport',action='store_true');a=p.parse_args();build(a.font,a.out,a.listing,a.transport)

#!/usr/bin/env python3
"""Generate original functional DIN-style signal-labelled NAND schematics.
Repeated labels denote connected nets; not a physical FPGA gate netlist.
"""
from pathlib import Path
from html import escape

DEST=Path(__file__).resolve().parent
def svg(name,title,groups,width=760,height=320):
    elements=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
              '<style>text{font-family:DejaVu Sans,sans-serif;fill:#12304a}.title{font-size:21px;font-weight:700}.sub{font-size:12px;fill:#476378}.gate{fill:#fff;stroke:#12304a;stroke-width:2}.wire{stroke:#12304a;stroke-width:2;fill:none}.net{font-size:13px;font-weight:600;fill:#0b6378}.group{fill:#f4f8fa;stroke:#c6d6df;stroke-width:1}.num{font-size:11px;fill:#516779}</style>',
              f'<rect width="{width}" height="{height}" fill="white"/>',
              f'<text class="title" x="18" y="28">{escape(title)}</text>',
              '<text class="sub" x="18" y="47">Funktionsschaltung · gleiche Netznamen sind elektrisch verbunden · kein FPGA-Physiknetz</text>']
    for label,x,y,w,h,gates in groups:
        elements+= [f'<rect class="group" x="{x}" y="{y}" width="{w}" height="{h}" rx="7"/>',
                    f'<text class="net" x="{x+11}" y="{y+19}">{escape(label)}</text>']
        for k,g in enumerate(gates):
            gx,gy,a,b,o=g
            # IEC rectangle with & and inversion bubble, explicit two inputs
            elements += [f'<path class="wire" d="M {gx-45} {gy+10} H {gx} M {gx-45} {gy+32} H {gx} M {gx+54} {gy+21} H {gx+94}"/>',
                         f'<rect class="gate" x="{gx}" y="{gy}" width="46" height="42"/>',
                         f'<circle class="gate" cx="{gx+50}" cy="{gy+21}" r="4"/>',
                         f'<text x="{gx+23}" y="{gy+25}" font-size="17" text-anchor="middle">&amp;</text>',
                         f'<text class="net" x="{gx-48}" y="{gy+6}" text-anchor="end">{escape(a)}</text>',
                         f'<text class="net" x="{gx-48}" y="{gy+29}" text-anchor="end">{escape(b)}</text>',
                         f'<text class="net" x="{gx+97}" y="{gy+17}">{escape(o)}</text>']
    elements.append('</svg>')
    (DEST/name).write_text('\n'.join(elements)+'\n')
# DIN/IEC logic notation & with negated output: practical signal-labelled
# drawing avoids ambiguous wire intersections for the entire net graph.
svg("nand-grundgatter.svg","Grundgatter aus NAND",[
 ("NOT",12,65,231,96,[(100,100,"a","a","y")]),
 ("AND",264,65,484,96,[(351,100,"a","b","t"),(601,100,"t","t","y")]),
 ("OR",12,174,736,96,[(100,209,"a","a","na"),(351,209,"b","b","nb"),(601,209,"na","nb","y")])
],height=282)
svg("xor-nand.svg","XOR – vier NAND-Gatter",[
 ("1 · gemeinsamer Zwischenwert",12,65,231,96,[(100,100,"a","b","t")]),
 ("2 · Zweige",264,65,484,96,[(351,100,"a","t","u"),(601,100,"b","t","v")]),
 ("3 · Ausgang",264,174,231,96,[(351,209,"u","v","y")])
],height=282)
svg("mux-nand.svg","2:1-Multiplexer – vier NAND-Gatter",[
 ("1 · Auswahl invertieren",12,65,231,96,[(100,100,"s","s","ns")]),
 ("2 · Datenpfade auswählen",264,65,484,96,[(351,100,"a","ns","t"),(601,100,"b","s","u")]),
 ("3 · Zweige zusammenführen",264,174,484,96,[(351,209,"t","u","y")])
],height=282)
svg("volladdierer-nand.svg","Volladdierer – neun NAND-Gatter",[
 ("1 · Erste XOR-Stufe: p = a XOR b",12,65,736,158,
  [(100,100,"a","b","gbar"),(351,100,"a","gbar","u"),(601,100,"b","gbar","v"),(351,165,"u","v","p")]),
 ("2 · Zweite XOR-Stufe: sum = p XOR cin",12,236,736,158,
  [(100,271,"p","cin","hbar"),(351,271,"p","hbar","w"),(601,271,"cin","hbar","z"),(351,336,"w","z","sum")]),
 ("3 · Übertrag: cout",12,407,736,96,[(351,442,"gbar","hbar","cout")])
],height=515)

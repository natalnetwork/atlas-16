#!/usr/bin/env python3
"""Embed an actual functional ARDP receipt in an offline HTML viewer."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'Software/simulator'
def main(receipt,out):
 raw=receipt.read_bytes();assert 0<len(raw)<=65536
 data=json.loads(raw);assert data['ok'] and data['provider']=='simulator-sdk32' and data['result']['provenance']=='functional-sdk32-executed'
 # Escape all HTML-significant characters in the JSON data script.
 packed=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
 template=(ROOT/'ardp_trace_viewer_template.html').read_text()
 assert template.count('/* VIEWER_CORE */')==template.count('/* DEMO_RECEIPT */')==1
 html=template.replace('/* VIEWER_CORE */',(ROOT/'ardp_trace_viewer.js').read_text()).replace('/* DEMO_RECEIPT */',packed)
 with out.open('x') as f:f.write(html)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.receipt,a.output)

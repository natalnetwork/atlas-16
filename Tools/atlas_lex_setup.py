#!/usr/bin/env python3
"""Compile literal document lexer rules + word table from AtlasEdit JSON.

ASL1 fixed 100 words, followed by selected ASW1 variable word table.
This is isolated native data, not a loaded setup or executable script.
"""
import argparse,json,re,struct
from pathlib import Path
from atlas_word_setup import encode_profile,filename_extension
def encode_lex(setup,filename):
    words=encode_profile(setup,filename)
    ext=filename_extension(filename)
    profile=next((p for p in setup["languages"] if ext in [x.lower() for x in p["extensions"]]),None)
    if profile is None:
        comments={"line":[],"block":[]};strings={"quotes":[],"multiline":[],"escape":"none"};numbers={"hex":False,"suffix":""}
    else:
        comments,strings,numbers=(profile.get(k) for k in ("comments","strings","numbers"))
    if not all(isinstance(x,dict) for x in (comments,strings,numbers)):raise ValueError("invalid lexical rules")
    def delim(s):
        if not isinstance(s,str) or not re.fullmatch(r"[!-~]{1,4}",s):raise ValueError("invalid literal delimiter")
        return [len(s),*map(ord,s),*[0]*(4-len(s))]
    line=comments.get("line");block=comments.get("block")
    if not isinstance(line,list) or len(line)>8 or not isinstance(block,list) or len(block)>4:raise ValueError("delimiter capacity")
    line_rows=[delim(s) for s in line]
    block_rows=[]
    for pair in block:
        if not isinstance(pair,list) or len(pair)!=2:raise ValueError("invalid block pair")
        block_rows.append(delim(pair[0])+delim(pair[1]))
    def quote_mask(values,multi):
        allowed={'"""':1,"'''":2} if multi else {'"':1,"'":2}
        if not isinstance(values,list) or len(values)>2 or any(not isinstance(q,str) or q not in allowed for q in values):raise ValueError("invalid quotes")
        return sum(allowed[q] for q in set(values))
    q=quote_mask(strings.get("quotes"),False);m=quote_mask(strings.get("multiline"),True)
    escape=strings.get("escape")
    if escape not in ("none","double","backslash"):raise ValueError("invalid escape mode")
    if type(numbers.get("hex")) is not bool or not isinstance(numbers.get("suffix"),str) or not re.fullmatch(r"[uUlL]{0,4}",numbers["suffix"]):raise ValueError("invalid number rules")
    suffix=sum(1<<"uUlL".index(c) for c in set(numbers["suffix"]))
    rules=[0x5341,0x314c,1,100,len(line_rows),len(block_rows),q,m,("none","double","backslash").index(escape),int(numbers["hex"]),suffix,len(words)]
    for row in line_rows:rules.extend(row)
    rules.extend([0]*(5*(8-len(line_rows))))
    for row in block_rows:rules.extend(row)
    rules.extend([0]*(10*(4-len(block_rows))))
    rules.extend([0]*8)
    assert len(rules)==100
    return words,rules
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("setup",type=Path);p.add_argument("filename");p.add_argument("output",type=Path);a=p.parse_args()
    raw=a.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:w,r=encode_lex(json.loads(raw),a.filename)
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    data=r+w
    with a.output.open("xb") as f:f.write(struct.pack("<"+"H"*len(data),*data))
    print(f"ASL1 + ASW1: {len(r)} + {len(w)} words")
if __name__=="__main__":main()

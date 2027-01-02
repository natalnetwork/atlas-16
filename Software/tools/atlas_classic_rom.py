#!/usr/bin/env python3
"""File-only Nand2Tetris .hack to exact flat Classic ROM payload.
Does not load, start, grant or configure any target."""
import argparse,hashlib,hmac,json,re,struct
from pathlib import Path
WORDS=32768
BYTES=2*WORDS
MAX_TEXT=18*WORDS
WORD=re.compile(rb'[01]{16}')
DIGEST=re.compile(r'[0-9a-f]{64}')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def legal(w):
    # Original A or C instruction encoding only (all hardware ALU
    # control combinations within a C instruction are permitted).
    return w<0x8000 or w>=0xe000
def pack(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_TEXT,'Classic ROM text empty or too large')
    lines=raw.replace(b'\r\n',b'\n').split(b'\n')
    if lines[-1]==b'':lines.pop()
    require(1<=len(lines)<=WORDS,'Classic ROM needs 1..32768 words')
    words=[]
    for no,line in enumerate(lines,1):
        require(WORD.fullmatch(line) is not None,f'line {no}: expected exactly 16 binary digits')
        w=int(line,2);require(legal(w),f'line {no}: invalid Classic instruction prefix')
        words.append(w)
    payload=struct.pack('<'+'H'*len(words),*words)+bytes((WORDS-len(words))*2)
    return payload,{'format_version':1,'mode':'classic','pages':1,'program_words':len(words),'rom_words':WORDS,
                    'payload_bytes':BYTES,'encoding':'little-endian-16','padding_word':0,
                    'sha256':hashlib.sha256(payload).hexdigest(),'physical_access_allowed':False}
def verify(payload,expected):
    if type(payload) is not bytes or len(payload)!=BYTES or type(expected) is not str or not DIGEST.fullmatch(expected):return False
    return hmac.compare_digest(hashlib.sha256(payload).hexdigest(),expected) and all(legal(w) for w, in struct.iter_unpack('<H',payload))
def stage(source,out):
    require(source.is_file() and not source.is_symlink() and 0<source.stat().st_size<=MAX_TEXT,'bounded regular .hack file required')
    require(not out.exists() and not out.is_symlink(),'output directory already exists')
    raw=source.read_bytes();payload,record=pack(raw)
    require(verify(payload,record['sha256']),'internal payload verification failed')
    out.mkdir()
    with (out/'classic.bin').open('xb') as f:f.write(payload)
    with (out/'classic.json').open('x',encoding='utf-8') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
    return record
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('new_output',type=Path)
    a=p.parse_args();print(json.dumps(stage(a.source,a.new_output),sort_keys=True,indent=2))

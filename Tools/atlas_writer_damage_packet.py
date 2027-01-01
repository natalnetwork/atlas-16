"""Compact proposed Writer damage list, not a physical allocation or grant.

Each ordered operation is three 16-bit words: address[15:0],
{12'b0, mask_code[1:0], address[17:16]}, masked value. Codes 1/2/3
are low/high/both bytes; zero is forbidden inside the counted list.
Only canonical, bounded, strictly increasing addresses are accepted.
The caller must separately compare the decoded list with the independently
validated exact plan and qualify surface ownership, font, drain and epoch.
"""
from atlas_writer_dirty import NWORDS
from atlas_atx3_gui_font import WORDS as FONT_WORDS
BANK_WORDS=4096
HEADER_WORDS=32
RECEIPT_TEXT_WORDS=56
MAX_OPS=512
OPS_WORDS=MAX_OPS*3
OPS_START=HEADER_WORDS+3*RECEIPT_TEXT_WORDS+FONT_WORDS
RESERVED_END=OPS_START+OPS_WORDS # exclusive; remaining words are reserved
assert FONT_WORDS==2003 and RESERVED_END==3739 and RESERVED_END<BANK_WORDS
MASKS={1:0x00ff,2:0xff00,3:0xffff}
CODES={v:k for k,v in MASKS.items()}

def encode_ops(ops):
    if not isinstance(ops,(list,tuple)) or len(ops)>MAX_OPS:raise ValueError('damage count')
    result=[];prior=-1
    for op in ops:
        if not isinstance(op,(list,tuple)) or len(op)!=3:raise ValueError('damage tuple')
        a,mask,value=op
        if any(type(x) is not int for x in op) or not prior<a<NWORDS or mask not in CODES or not 0<=value<=65535 or value&~mask:
            raise ValueError('damage operation')
        result.extend((a&65535,(a>>16)|(CODES[mask]<<2),value));prior=a
    result.extend([0]*(OPS_WORDS-len(result)))
    return tuple(result)

def decode_ops(words,count):
    if type(count) is not int or not 0<=count<=MAX_OPS or not isinstance(words,(list,tuple)) or len(words)!=OPS_WORDS:
        raise ValueError('damage extent')
    if any(type(w) is not int or not 0<=w<=65535 for w in words) or any(words[3*count:]):
        raise ValueError('damage padding')
    result=[];prior=-1
    for i in range(count):
        low,flags,value=words[3*i:3*i+3]
        if flags&0xfff0 or flags>>2 not in MASKS:raise ValueError('damage flags')
        address=low|((flags&3)<<16);mask=MASKS[flags>>2]
        if not prior<address<NWORDS or value&~mask:raise ValueError('damage bounds/order/mask')
        result.append((address,mask,value));prior=address
    return tuple(result)

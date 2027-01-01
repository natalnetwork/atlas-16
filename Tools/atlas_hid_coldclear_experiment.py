#!/usr/bin/env python3
"""Source-only experiment: extend exact physical ROM cold RAM clear.

Not the accepted AFSM5 image. No production trust pins changed.
"""
import hashlib,struct
from atlas_45mhz_profile import need
BASE_PIN="7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43"
from hack_ref import Hack

PIN='5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a'
CONTEXT=(0x0010,0xec10,0x000d,0xe308,0x000d,0xfc20,0xea88,0x000d,
         0xfdd8,0x0100,0xe4d0,0x0004,0xe304,0x0100,0xec10,0x0000,0xe308)
def coldclear(raw):
    need(len(raw)==180224 and hashlib.sha256(raw).hexdigest()==BASE_PIN,'wrong base')
    words=list(struct.unpack('<90112H',raw))
    need(tuple(words[:len(CONTEXT)])==CONTEXT,'cold clear instruction context drift')
    words[9]=16384
    result=struct.pack('<90112H',*words)
    need(hashlib.sha256(result).hexdigest()==PIN,'unexpected cold clear pin')
    return result

def patch_test_c_pin(source):
    """Replace only the exact old C pin in an isolated test source copy."""
    import re
    pattern=r'(static const uint8_t exact_rom\[32\]=\{)([^}]*)(\};)'
    matches=[]
    for m in re.finditer(pattern,source):
        values=re.findall(r'0x([0-9a-f]{2})',m[2])
        need(len(values)==32 and re.fullmatch(r'[0-9a-fx,\s]+',m[2]) is not None,'unexpected C pin content')
        if bytes.fromhex(''.join(values)).hex()==BASE_PIN:matches.append(m)
    need(len(matches)==1,'missing or ambiguous exact old test C pin')
    m=matches[0]
    data=','.join('0x'+PIN[i:i+2] for i in range(0,64,2))
    return source[:m.start(2)]+data+source[m.end(2):]

def verify(raw):
    class Oracle(Hack):
        def __init__(self):
            super().__init__()
            self.ram=[(i^0xa55a)&0xffff for i in range(0x4000)]
            self.screen=[0x5a5a]*0x2000
            self.cleared=[]
        def write(self,a,v):
            if a!=13:self.cleared.append((a,v))
            super().write(a,v)
    results=[]
    for image,limit in ((raw,256),(coldclear(raw),16384)):
        c=Oracle();original=c.ram[:];words=struct.unpack('<90112H',image);n=0
        while c.pc!=13 and n<200000:
            c.step(words[c.pc]);n+=1
        assert c.pc==13 and c.ram[13]==limit
        assert c.cleared==[(i,0) for i in range(16,limit)]
        assert c.ram[16:limit]==[0]*(limit-16)
        assert c.ram[limit:]==original[limit:] and c.ram[:13]==original[:13] and c.ram[14:16]==original[14:16]
        assert c.screen==[0x5a5a]*0x2000
        # Identical next instructions still initialize SP=256.
        for _ in range(4):c.step(words[c.pc])
        assert c.ram[0]==256 and c.pc==17
        results.append(n)
    assert results[1]-results[0]==(16384-256)*9
    for bad in (raw[:-2],bytes([raw[0]^1])+raw[1:],coldclear(raw)):
        try:coldclear(bad)
        except ValueError:pass
        else:raise AssertionError('unapproved cold-clear input accepted')
    def array(pin):return 'static const uint8_t exact_rom[32]={'+','.join('0x'+pin[i:i+2] for i in range(0,64,2))+'};'
    exact=array(BASE_PIN);other=array('aa'*32)
    assert patch_test_c_pin(other+'\n'+exact)==other+'\n'+array(PIN)
    for wrong in (other,exact+exact,exact.replace('0x7a','0x79',1)):
        try:patch_test_c_pin(wrong)
        except ValueError:pass
        else:raise AssertionError('missing/ambiguous old C pin accepted')
    return results

if __name__=='__main__':
    import sys
    from pathlib import Path
    p=Path(sys.argv[1]);raw=p.read_bytes()
    print('PASS independent poisoned-RAM oracle, exact clear-loop instruction counts',verify(raw))

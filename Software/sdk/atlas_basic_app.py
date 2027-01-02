#!/usr/bin/env python3
"""Atlas BASIC App 0.11 host crosscompiler (opt-in compact bounds): source -> existing ATX3 bytecode.

No evaluation of source as host code, host I/O or new guest services.
The separate ATX2 batch compiler is unchanged.
"""
import re
import struct
from atlas_basic import BasicError, _Line
from atlas_os_api import AtlasProgram

TEXT,GUI,BOTH=1,2,3
PROFILES={"TEXT":TEXT,"GUI":GUI,"BOTH":BOTH}
EVENTS={"START":0,"KEY":1,"ACTION":2,"MODE":3}
CONSTANTS={**PROFILES,**EVENTS,"TRUE":65535,"FALSE":0}
QUERIES={"EVENTKIND":32,"EVENTVALUE":33,"DISPLAYMODE":34}
KEYWORDS=set(CONSTANTS)|set(QUERIES)|set(
    "APP DIM ON ENDON DRAW ENDDRAW IF THEN ELSE ENDIF WHILE WEND FOR TO NEXT LET REM AND OR XOR NOT LABEL LABELU LABELBUF TEXTVIEW BUTTON STEP EXIT PRINT PRINTU PUTC OSVERSION OSABIVER OSCAPS ABIVERSION CAPABILITIES GFXWIDTH GFXHEIGHT GFXCLEAR FILLRECT PRESENT".split())
TOKEN=re.compile(r'(?P<string>"(?:[^"\r\n]|"")*")|(?P<number>[0-9]+)|(?P<strname>[A-Za-z][A-Za-z0-9_]*\$)|(?P<name>[A-Za-z][A-Za-z0-9_]*)|(?P<symbol><=|>=|<>|[<>=()+,\-*/])',re.ASCII)
MAX_SCALARS=52
MAX_FOR=4
MAX_MEMORY=2048
MAX_CODE=1018

def tokenize(line):
    tokens=[];at=0
    while at<len(line):
        if line[at] in " \t":at+=1;continue
        m=TOKEN.match(line,at)
        if not m:raise BasicError(f"invalid token at column {at+1}")
        k=m.lastgroup;v=m.group()
        tokens.append((k,v.upper() if k in ("name","strname") else v));at=m.end()
        if len(tokens)>4096:raise BasicError("source complexity limit")
    return tokens

def literal(tok):
    if tok[0]!="string":raise BasicError("literal string required")
    text=tok[1][1:-1].replace('""','"')
    if any(not 32<=ord(c)<=126 for c in text) or len(text)>1024:
        raise BasicError("printable ASCII literal limit 1024")
    return text

def valid_name(token):
    k,name=token
    if k!="name" or len(name)>32 or name in KEYWORDS:raise BasicError("invalid or reserved identifier")
    return name

class AppProgram(AtlasProgram):
    def __init__(self,*,compact_bounds=False,compact_formatter=False,fast_formatter=False):
        super().__init__()
        if type(compact_bounds) is not bool:raise BasicError("compact_bounds must be boolean")
        if type(compact_formatter) is not bool:raise BasicError("compact_formatter must be boolean")
        if type(fast_formatter) is not bool:raise BasicError("fast_formatter must be boolean")
        if compact_formatter and fast_formatter:raise BasicError("formatter modes are mutually exclusive")
        self.compact_formatter=compact_formatter
        self.fast_formatter=fast_formatter
        self.compact_bounds=compact_bounds;self.range_faults=[]
        self.calls=[]
        self.div_calls=[]
        self.string_calls=[]
        self.case_calls={True:[],False:[]}
        self.val_calls=[]
        self.compare_calls=[]
        self.concat_calls=[]
    def _emit(self,op,arg=0):
        if len(self._ins)>=MAX_CODE:raise BasicError("ATX3 instruction limit (1018)")
        super()._emit(op,arg)
    def sys(self,n):self._emit(18,n)
    def dup(self):self._emit(3)
    def drop(self):self._emit(2)
    def mload(self):self._emit(19)
    def mstore(self):self._emit(20)
    def fault_memory(self):
        # Deliberately invalid app-local address, never native RAM or MMIO.
        self.push(65535);self.mload();self.drop()
    def check_range(self,n,*,inclusive=False):
        """Keep top value; fault transaction on a negative or too-large word."""
        if self.compact_bounds:
            # Flip the sign bit of both words: signed LT now orders
            # unsigned indices, excluding every negative 16-bit word
            # and checking the exact inclusive/exclusive upper bound.
            self.dup();self.push(32768);self.xor();self.push(n^32768)
            self.compare("<=" if inclusive else "<")
            self.range_faults.append(self.jump_if_zero());return
        self.dup();self.push(0);self.compare("<");nonnegative=self.jump_if_zero()
        self.fault_memory();self.patch(nonnegative)
        self.dup();self.push(n);self.compare("<=" if inclusive else "<")
        fault=self.jump_if_zero();done=self.jump()
        self.patch(fault);self.fault_memory();self.patch(done)
    def mul(self):
        """Two stacked words -> modulo product in at most 16 iterations."""
        x,y,mask,result=56,57,58,59
        self.store(y);self.store(x);self.push(1);self.store(mask)
        self.push(0);self.store(result)
        loop=self.position()
        self.load(mask);done=self.jump_if_zero()
        self.load(y);self.load(mask);self.bit_and();skip=self.jump_if_zero()
        self.load(result);self.load(x);self.add();self.store(result);self.patch(skip)
        for loc in (x,mask):
            self.load(loc);self.dup();self.add();self.store(loc)
        self.jump(loop);self.patch(done);self.load(result)
    def div(self,remainder=False):
        """Two stacked words -> signed truncating quotient or remainder."""
        ident=len(self.div_calls)+1+(32768 if remainder else 0)
        self.push(ident);self.store(62);call=self.jump()
        self.div_calls.append((call,ident,self.position()))
    def emit_divider(self):
        if not self.div_calls:return
        target=self.position()
        for call,_,_ in self.div_calls:self.patch(call,target)
        x,y,rem,quo,rounds,sign,ret=56,57,58,59,60,61,62
        has_mod=any(ident>=32768 for _,ident,_ in self.div_calls)
        dividend_sign=63
        self.store(y);self.store(x)
        if has_mod:
            self.load(x);self.push(0);self.compare("<");self.store(dividend_sign)
        self.load(y);zero=self.jump_if_zero();nonzero=self.jump()
        self.patch(zero);self.fault_memory();self.patch(nonzero)
        self.push(0);self.store(sign)
        for loc in (x,y):
            self.load(loc);self.push(0);self.compare("<");positive=self.jump_if_zero()
            self.push(0);self.load(loc);self.sub();self.store(loc)
            self.load(sign);self.bit_not();self.store(sign);self.patch(positive)
        self.push(0);self.store(rem);self.push(0);self.store(quo)
        self.push(16);self.store(rounds)
        loop=self.position()
        # Magnitudes <=32768 imply partial remainder never exceeds 65535.
        self.load(rem);self.dup();self.add();self.store(rem)
        self.load(x);self.push(0);self.compare("<");no_bit=self.jump_if_zero()
        self.load(rem);self.push(1);self.add();self.store(rem);self.patch(no_bit)
        for loc in (x,quo):
            self.load(loc);self.dup();self.add();self.store(loc)
        # Flip sign bit of both operands for exact unsigned comparison.
        self.load(rem);self.push(32768);self.xor()
        self.load(y);self.push(32768);self.xor();self.compare(">=");skip=self.jump_if_zero()
        self.load(rem);self.load(y);self.sub();self.store(rem)
        self.load(quo);self.push(1);self.add();self.store(quo);self.patch(skip)
        self.load(rounds);self.push(1);self.sub();self.dup();self.store(rounds)
        done=self.jump_if_zero();self.jump(loop);self.patch(done)
        if has_mod:
            self.load(ret);self.push(0);self.compare("<");quotient=self.jump_if_zero()
            self.load(dividend_sign);nonnegative=self.jump_if_zero()
            self.push(0);self.load(rem);self.sub();rem_ready=self.jump()
            self.patch(nonnegative);self.load(rem);self.patch(rem_ready)
            result_ready=self.jump();self.patch(quotient)
        self.load(sign);positive=self.jump_if_zero()
        self.push(0);self.load(quo);self.sub();ready=self.jump()
        self.patch(positive);self.load(quo);self.patch(ready)
        if has_mod:self.patch(result_ready)
        # All calls execute serially after operands have been evaluated;
        # no nested activation or overlap with the numeric formatter.
        for _,ident,where in self.div_calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def numeric_string(self,signed=True):
        # Shared formatter returns pointer=0 and length in existing scratch.
        self.store(60);self.push(int(signed));self.store(59)
        ident=len(self.calls)+1
        self.push(ident);self.store(58);call=self.jump()
        self.calls.append((call,ident,self.position()))
    def numeric_label(self,signed):
        # x,y remain below value; shared formatter preserves them.
        self.numeric_string(signed);self.sys(36)
    def val_string(self):
        # Stacked source pointer, length; shared decimal parser returns word.
        ident=len(self.val_calls)+1
        self.push(ident);self.store(63);call=self.jump()
        self.val_calls.append((call,ident,self.position()))
    def compare_strings(self):
        # source pointers and lengths are on the stack, return -1/0/1.
        ident=len(self.compare_calls)+1
        self.push(ident);self.store(63);call=self.jump()
        self.compare_calls.append((call,ident,self.position()))
    def concat_strings(self):
        # a,na,b,nb,destination header,capacity on the native stack.
        ident=len(self.concat_calls)+1
        self.push(ident);self.store(63);call=self.jump()
        self.concat_calls.append((call,ident,self.position()))
    def emit_string_concat(self):
        if not self.concat_calls:return
        target=self.position()
        for call,_,_ in self.concat_calls:self.patch(call,target)
        a,na,b,nb,dest,cap,index,ret=56,57,58,59,60,61,62,63
        for loc in (cap,dest,nb,b,na,a):self.store(loc)
        for loc in (na,nb):
            self.load(loc);self.check_range(1024,inclusive=True);self.drop()
        self.load(na);self.load(nb);self.add();self.load(cap);self.compare("<=")
        bad=self.jump_if_zero();ok=self.jump();self.patch(bad);self.fault_memory();self.patch(ok)
        # Copy suffix right-to-left FIRST so b=dest+1 is safe.
        # Prefix remains intact (suffix starts at original na).
        self.load(nb);self.store(index)
        suffix=self.position();self.load(index);suffix_done=self.jump_if_zero()
        self.load(index);self.push(1);self.sub();self.store(index)
        self.load(dest);self.push(1);self.add();self.load(na);self.add();self.load(index);self.add()
        self.load(b);self.load(index);self.add();self.mload();self.mstore()
        self.jump(suffix);self.patch(suffix_done)
        self.push(0);self.store(index)
        prefix=self.position();self.load(index);self.load(na);self.compare("<");prefix_done=self.jump_if_zero()
        self.load(dest);self.push(1);self.add();self.load(index);self.add()
        self.load(a);self.load(index);self.add();self.mload();self.mstore()
        self.load(index);self.push(1);self.add();self.store(index);self.jump(prefix);self.patch(prefix_done)
        # Publish length only after both spans have been copied.
        self.load(dest);self.load(na);self.load(nb);self.add();self.mstore()
        for _,ident,where in self.concat_calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def emit_string_compare(self):
        if not self.compare_calls:return
        target=self.position()
        for call,_,_ in self.compare_calls:self.patch(call,target)
        a,na,b,nb,ca,cb,ret=56,57,58,59,60,61,63
        for loc in (nb,b,na,a):self.store(loc)
        loop=self.position()
        self.load(na);left_end=self.jump_if_zero()
        self.load(nb);right_end=self.jump_if_zero()
        self.load(a);self.mload();self.store(ca)
        self.load(b);self.mload();self.store(cb)
        self.load(ca);self.load(cb);self.compare("==");diff=self.jump_if_zero()
        for addr,length in ((a,na),(b,nb)):
            self.load(addr);self.push(1);self.add();self.store(addr)
            self.load(length);self.push(1);self.sub();self.store(length)
        self.jump(loop)
        self.patch(diff)
        self.load(ca);self.load(cb);self.compare("<");greater=self.jump_if_zero()
        less=self.jump()
        self.patch(left_end);self.load(nb);equal=self.jump_if_zero()
        self.patch(less);self.push(65535);less_done=self.jump()
        self.patch(right_end);self.patch(greater);self.push(1);greater_done=self.jump()
        self.patch(equal);self.push(0)
        self.patch(less_done);self.patch(greater_done)
        for _,ident,where in self.compare_calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def emit_val_parser(self):
        if not self.val_calls:return
        target=self.position()
        for call,_,_ in self.val_calls:self.patch(call,target)
        ptr,remaining,mag,sign,digit,seen,ret=56,57,58,59,60,61,63
        self.store(remaining);self.store(ptr)
        for loc in (mag,sign,seen):self.push(0);self.store(loc)
        def ensure():
            bad=self.jump_if_zero();ok=self.jump();self.patch(bad);self.fault_memory();self.patch(ok)
        def readchar():self.load(ptr);self.mload()
        def advance():
            self.load(ptr);self.push(1);self.add();self.store(ptr)
            self.load(remaining);self.push(1);self.sub();self.store(remaining)
        leading=self.position()
        self.load(remaining);ensure()
        readchar();self.push(32);self.compare("==");not_space=self.jump_if_zero()
        advance();self.jump(leading);self.patch(not_space)
        readchar();self.push(45);self.compare("==");not_minus=self.jump_if_zero()
        self.push(1);self.store(sign);advance();begin=self.jump()
        self.patch(not_minus)
        readchar();self.push(43);self.compare("==");not_plus=self.jump_if_zero()
        advance();self.patch(not_plus);self.patch(begin)
        parse=self.position()
        self.load(remaining);end_digits=self.jump_if_zero()
        readchar();self.store(digit)
        self.load(digit);self.push(32);self.compare("==");not_trailing=self.jump_if_zero();trailing=self.jump()
        self.patch(not_trailing)
        self.load(digit);self.push(48);self.compare(">=");ensure()
        self.load(digit);self.push(57);self.compare("<=");ensure()
        self.load(digit);self.push(48);self.sub();self.store(digit)
        self.load(mag);self.check_range(3276,inclusive=True);self.drop()
        self.load(mag);self.push(3276);self.compare("==");skip=self.jump_if_zero()
        self.load(digit);self.push(7);self.load(sign);self.add();self.compare("<=");ensure();self.patch(skip)
        # 2*m + 8*m; the checked bound prevents overflow except the
        # deliberately accepted signed minimum magnitude 32768.
        self.load(mag);self.dup();self.add()
        self.load(mag)
        for _ in range(3):self.dup();self.add()
        self.add();self.load(digit);self.add();self.store(mag)
        self.push(1);self.store(seen);advance();self.jump(parse)
        self.patch(trailing);tail=self.position()
        self.load(remaining);end_tail=self.jump_if_zero()
        readchar();self.push(32);self.compare("==");ensure();advance();self.jump(tail)
        self.patch(end_digits);self.patch(end_tail)
        self.load(seen);ensure()
        self.load(sign);positive=self.jump_if_zero()
        self.push(0);self.load(mag);self.sub();ready=self.jump()
        self.patch(positive);self.load(mag);self.patch(ready)
        for _,ident,where in self.val_calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def emit_formatter(self):
        if not self.calls:return
        target=self.position()
        for call,_,_ in self.calls:self.patch(call,target)
        residue,digit,length,started=60,61,62,63
        def append_digit():
            self.load(length);self.load(digit);self.push(48);self.add();self.mstore()
            self.load(length);self.push(1);self.add();self.store(length)
        self.push(0);self.store(length);self.push(0);self.store(started)
        self.load(59);unsigned=self.jump_if_zero()
        self.load(residue);self.push(0);self.compare("<");positive=self.jump_if_zero()
        self.push(0);self.push(45);self.mstore();self.push(1);self.store(length)
        self.push(0);self.load(residue);self.sub();self.store(residue)
        self.patch(unsigned);self.patch(positive)
        if self.compact_formatter:
            # Signed-mode local 59 is no longer needed after sign handling.
            # Reuse it for the five exact decimal powers. No extra heap,
            # locals, opcodes or native RAM access.
            power=59
            # Bias magnitude and powers once: signed comparison then
            # orders unsigned residues directly. Subtraction is safe
            # because the compare established residue >= actual power.
            self.load(residue);self.push(0x8000);self.xor();self.store(residue)
            self.push(10000^0x8000);self.store(power)
            outer=self.position();self.push(0);self.store(digit)
            loop=self.position()
            self.load(residue);self.load(power);self.compare(">=")
            done=self.jump_if_zero()
            self.load(residue);self.load(power);self.push(0x8000);self.xor();self.sub();self.store(residue)
            self.load(digit);self.push(1);self.add();self.store(digit);self.jump(loop)
            self.patch(done)
            # Units always append, including zero. Its short final
            # path avoids doing the unit-power comparison twice per digit.
            self.load(power);self.push(1^0x8000);self.compare("==")
            more=self.jump_if_zero();append_digit();finished=self.jump();self.patch(more)
            self.load(started);self.load(digit);self.bit_or();skip=self.jump_if_zero()
            append_digit();self.push(1);self.store(started);self.patch(skip)
            # Private local 59 contains exactly one of the five powers
            # by induction: the initial constant and only these four
            # transitions assign it. Split the remaining transitions
            # in a balanced tree rather than a sequential walk.
            self.load(power);self.push(1000^0x8000);self.compare(">=")
            low=self.jump_if_zero()
            self.load(power);self.push(10000^0x8000);self.compare("==")
            high_second=self.jump_if_zero();self.push(1000^0x8000);high_join=self.jump()
            self.patch(high_second);self.push(100^0x8000);both_join=self.jump()
            self.patch(low)
            self.load(power);self.push(100^0x8000);self.compare("==")
            low_second=self.jump_if_zero();self.push(10^0x8000);low_join=self.jump()
            self.patch(low_second);self.push(1^0x8000)
            self.patch(high_join);self.patch(both_join);self.patch(low_join)
            self.store(power);self.jump(outer);self.patch(finished)
        else:
            if self.fast_formatter:
                # Bias once: exact monotonic unsigned order under signed
                # comparison. A successful compare proves that subtracting
                # the positive power leaves the biased magnitude in range.
                self.load(residue);self.push(0x8000);self.xor();self.store(residue)
            for power in (10000,1000,100,10,1):
                self.push(0);self.store(digit)
                loop=self.position()
                self.load(residue)
                if not self.fast_formatter:self.push(0x8000);self.xor()
                self.push(power^0x8000);self.compare(">=");done=self.jump_if_zero()
                self.load(residue);self.push(power);self.sub();self.store(residue)
                self.load(digit);self.push(1);self.add();self.store(digit);self.jump(loop)
                self.patch(done);skip=None
                if power!=1:
                    self.load(started);self.load(digit);self.bit_or();skip=self.jump_if_zero()
                append_digit()
                self.push(1);self.store(started)
                if skip is not None:self.patch(skip)
        self.push(0);self.load(length)
        for _,ident,ret in self.calls:
            self.load(58);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(ret);self.patch(skip)
        self.fault_memory();self._emit(21)
    def string_copy(self):
        # Stacked source pointer, length, destination header, capacity,
        # append offset. No nested activation; operands are evaluated first.
        ident=len(self.string_calls)+1
        self.push(ident);self.store(63);call=self.jump()
        self.string_calls.append((call,ident,self.position()))
    def case_string(self,upper):
        calls=self.case_calls[upper];ident=len(calls)+1
        self.push(ident);self.store(63);call=self.jump()
        calls.append((call,ident,self.position()))
    def emit_case_copier(self,upper):
        calls=self.case_calls[upper]
        if not calls:return
        target=self.position()
        for call,_,_ in calls:self.patch(call,target)
        src,length,dest,cap,orig,ret=56,57,58,59,60,63
        for loc in (cap,dest,length,src):self.store(loc)
        self.load(length);self.check_range(1024,inclusive=True);self.drop()
        self.load(length);self.load(cap);self.compare("<=")
        bad=self.jump_if_zero();valid=self.jump();self.patch(bad);self.fault_memory();self.patch(valid)
        self.load(length);self.store(orig)
        self.load(dest);self.push(1);self.add();self.store(dest)
        loop=self.position();self.load(length);done=self.jump_if_zero()
        self.load(dest);self.load(src);self.mload()
        # Unsigned (char - alphabet start) < 26 using signed compare.
        # This leaves even non-ASCII words outside the alphabet unchanged.
        self.dup();self.push(97 if upper else 65);self.sub();self.push(32768);self.xor()
        self.push(32794);self.compare("<");outside=self.jump_if_zero()
        self.push(65504 if upper else 32);self.add()
        self.patch(outside);self.mstore()
        for loc,op in ((src,self.add),(dest,self.add),(length,self.sub)):
            self.load(loc);self.push(1);op();self.store(loc)
        self.jump(loop);self.patch(done)
        self.load(dest);self.load(orig);self.sub();self.push(1);self.sub();self.load(orig);self.mstore()
        for _,ident,where in calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def emit_string_copier(self):
        if not self.string_calls:return
        target=self.position()
        for call,_,_ in self.string_calls:self.patch(call,target)
        src,length,dest,cap,offset,index,ret=56,57,58,59,60,61,63
        for loc in (offset,cap,dest,length,src):self.store(loc)
        # Both lengths are compiler-owned words (0..1024). Confirm
        # nonnegative independently and check total before touching data.
        for loc in (offset,length):
            self.load(loc);self.check_range(1024,inclusive=True);self.drop()
        self.load(offset);self.load(length);self.add();self.load(cap);self.compare("<=")
        bad=self.jump_if_zero();valid=self.jump();self.patch(bad);self.fault_memory();self.patch(valid)
        self.push(0);self.store(index)
        loop=self.position();self.load(index);self.load(length);self.compare("<");done=self.jump_if_zero()
        self.load(dest);self.push(1);self.add();self.load(offset);self.add();self.load(index);self.add()
        self.load(src);self.load(index);self.add();self.mload();self.mstore()
        self.load(index);self.push(1);self.add();self.store(index);self.jump(loop);self.patch(done)
        # The visible length is published only after the entire copy.
        self.load(dest);self.load(offset);self.load(length);self.add();self.mstore()
        for _,ident,where in self.string_calls:
            self.load(ret);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(where);self.patch(skip)
        self.fault_memory();self._emit(21)
    def finish(self,flags,te,ge,mem,budget):
        self.emit_divider()
        self.emit_val_parser()
        self.emit_string_compare()
        self.emit_string_concat()
        self.emit_formatter()
        self.emit_string_copier()
        self.emit_case_copier(True)
        self.emit_case_copier(False)
        if self.range_faults:
            target=self.position()
            for branch in self.range_faults:self.patch(branch,target)
            self.fault_memory();self.jump(target)
        if self._unpatched or any(op in (13,14) and arg>=len(self._ins) for op,arg in self._ins):
            raise BasicError("invalid branch fixup")
        if not 1<=len(self._ins)<=MAX_CODE or not 1<=mem<=MAX_MEMORY:raise BasicError("ATX3 capacity")
        return struct.pack("<4s10H",b"ATX3",3,24,len(self._ins),flags,te,ge,mem,budget,0,0)+b"".join(struct.pack("<HH",*i) for i in self._ins)

class Line(_Line):
    def __init__(self,tokens,p,scalars,arrays,strings,section,buffers=None):
        super().__init__(tokens,p,scalars)
        self.arrays=arrays;self.strings=strings;self.section=section;self.buffers=buffers if buffers is not None else {}
    def expression(self,depth=0):
        self._xor(depth)
        while self.accept("name","OR"):self._xor(depth);self.p.bit_or()
    def _xor(self,depth):
        self._and(depth)
        while self.accept("name","XOR"):self._and(depth);self.p.xor()
    def _and(self,depth):
        self._add(depth)
        while self.accept("name","AND"):self._add(depth);self.p.bit_and()
    def _add(self,depth):
        self._mul(depth)
        while self.peek() in (("symbol","+"),("symbol","-")):
            op=self.take()[1];self._mul(depth);(self.p.add if op=="+" else self.p.sub)()
    def _mul(self,depth):
        self.factor(depth)
        while self.peek() in (("symbol","*"),("symbol","/"),("name","MOD")):
            op=self.take()[1];self.factor(depth)
            if op=="*":self.p.mul()
            else:self.p.div(remainder=op=="MOD")
    def address(self,name,depth=0):
        if name not in self.arrays:raise BasicError("declared array required")
        base,n=self.arrays[name]
        self.require("symbol","(");self.expression(depth+1);self.require("symbol",")")
        self.p.check_range(n);self.p.push(base);self.p.add()
    def factor(self,depth):
        if depth>48:raise BasicError("expression nesting limit")
        if self.accept("symbol","-"):
            self.p.push(0);self.factor(depth+1);self.p.sub()
        elif self.accept("name","NOT"):
            self.factor(depth+1);self.p.bit_not()
        elif self.accept("symbol","("):
            self.expression(depth+1);self.require("symbol",")")
        else:
            k,v=self.take()
            if k=="number":
                if len(v)>5 or int(v)>65535:raise BasicError("16-bit decimal word required")
                self.p.push(int(v))
            elif k=="name":
                if v in CONSTANTS:self.p.push(CONSTANTS[v])
                elif v in QUERIES:
                    self.require("symbol","(");self.require("symbol",")");self.p.sys(QUERIES[v])
                elif v in ("LEN","ASC","VAL") and self.peek()==("symbol","(") and self.at+1<len(self.tokens) and self.tokens[self.at+1][0]=="strname":
                    self.require("symbol","(");header,_=self.string_variable(self.take());self.require("symbol",")")
                    if v=="LEN":self.p.push(header);self.p.mload()
                    elif v=="VAL":
                        self.p.push(header+1);self.p.push(header);self.p.mload();self.p.val_string()
                    else:
                        self.p.push(header);self.p.mload();empty=self.p.jump_if_zero();ok=self.p.jump()
                        self.p.patch(empty);self.p.fault_memory();self.p.patch(ok)
                        self.p.push(header+1);self.p.mload()
                elif v in self.variables:self.p.load(self.variables[v])
                elif v in self.arrays:self.address(v,depth);self.p.mload()
                else:raise BasicError(f"unknown identifier {v}")
            else:raise BasicError("word expression required")
    def condition(self):
        if self.peek()[0] in ("string","strname"):
            self.string(1024)
            k,op=self.take()
            mapping={"=":"==","<>":"!=","<":"<","<=":"<=",">":">",">=":">="}
            if k!="symbol" or op not in mapping:raise BasicError("string comparison relation required")
            self.string(1024)
            self.p.compare_strings();self.p.push(0);self.p.compare(mapping[op])
        else:super().condition()
    def comma(self):self.require("symbol",",")
    def args(self,n):
        for i in range(n):
            if i:self.comma()
            self.expression()
    def string_variable(self,token):
        k,v=token
        if k!="strname" or v not in self.buffers:raise BasicError("declared string variable required")
        return self.buffers[v]
    def string(self,cap):
        if self.peek()[0]=="strname":
            header,n=self.string_variable(self.take())
            self.p.push(header+1);self.p.push(header);self.p.mload()
            if n>cap:self.p.check_range(cap,inclusive=True)
        else:
            s=literal(self.take())
            if len(s)>cap:raise BasicError(f"string exceeds {cap} characters")
            self.p.push(self.strings[s]);self.p.push(len(s))
    def string_operand(self,cap,append=False):
        if (self.peek()==("strname","STR$") and self.at+1<len(self.tokens)
                and self.tokens[self.at+1]==("symbol","(")):
            self.take();self.require("symbol","(");self.expression();self.require("symbol",")")
            self.p.numeric_string()
        elif self.accept("strname","CHR$"):
            # Formatter scratch word 0, not source array storage.
            self.p.push(0);self.require("symbol","(");self.expression();self.require("symbol",")")
            self.p.check_range(127)
            self.p.dup();self.p.push(32);self.p.compare(">=");bad=self.p.jump_if_zero();ok=self.p.jump()
            self.p.patch(bad);self.p.fault_memory();self.p.patch(ok);self.p.mstore()
            self.p.push(0);self.p.push(1)
        elif self.accept("strname","LEFT$"):
            if append:raise BasicError("LEFT$ requires separate assignment")
            self.require("symbol","(");header,_=self.string_variable(self.take());self.comma()
            self.p.push(header+1);self.expression();self.require("symbol",")")
            self.p.dup();self.p.push(0);self.p.compare(">=");bad=self.p.jump_if_zero();ok=self.p.jump()
            self.p.patch(bad);self.p.fault_memory();self.p.patch(ok)
            self.p.dup();self.p.push(header);self.p.mload();self.p.compare("<=");clamp=self.p.jump_if_zero();done=self.p.jump()
            self.p.patch(clamp);self.p.drop();self.p.push(header);self.p.mload();self.p.patch(done)
        elif (self.peek() in (("strname","RIGHT$"),("strname","MID$"))
              and self.at+1<len(self.tokens) and self.tokens[self.at+1]==("symbol","(")):
            kind=self.take()[1]
            if append:raise BasicError(f"{kind} requires separate assignment")
            self.require("symbol","(");header,_=self.string_variable(self.take());self.comma()
            self.expression()
            if kind=="MID$":self.comma();self.expression()
            self.require("symbol",")")
            # Evaluate both expressions before reserving shared locals,
            # since multiplication/division use the same scratch range.
            count,offset,length=56,57,58
            self.p.check_range(1024,inclusive=True);self.p.store(count)
            if kind=="MID$":
                self.p.push(1);self.p.sub()
                self.p.check_range(1024,inclusive=True);self.p.store(offset)
            self.p.push(header);self.p.mload();self.p.store(length)
            def ensure():
                bad=self.p.jump_if_zero();ok=self.p.jump()
                self.p.patch(bad);self.p.fault_memory();self.p.patch(ok)
            if kind=="RIGHT$":
                self.p.load(count);self.p.load(length);self.p.compare("<=");ensure()
                self.p.load(length);self.p.load(count);self.p.sub();self.p.store(offset)
            else:
                self.p.load(offset);self.p.load(length);self.p.compare("<=");ensure()
                self.p.load(count);self.p.load(length);self.p.load(offset);self.p.sub();self.p.compare("<=");ensure()
            self.p.push(header+1);self.p.load(offset);self.p.add();self.p.load(count)
        elif self.peek()[0]=="strname":
            header,_=self.string_variable(self.take());self.p.push(header+1);self.p.push(header);self.p.mload()
        else:
            s=literal(self.take())
            if len(s)>cap:raise BasicError(f"string exceeds {cap} characters")
            self.p.push(self.strings[s]);self.p.push(len(s))
    def string_assignment(self,name):
        header,cap=self.string_variable(("strname",name))
        self.require("symbol","=")
        if (self.peek() in (("strname","UCASE$"),("strname","LCASE$"))
                and self.at+1<len(self.tokens) and self.tokens[self.at+1]==("symbol","(")):
            upper=self.take()[1]=="UCASE$"
            self.require("symbol","(");self.string(1024);self.require("symbol",")");self.end()
            self.p.push(header);self.p.push(cap);self.p.case_string(upper);return
        append=self.peek()==("strname",name) and self.at+1<len(self.tokens) and self.tokens[self.at+1]==("symbol","+")
        if append:self.take();self.take()
        elif (self.peek()[0] in ("string","strname") and self.at+1<len(self.tokens)
                and self.tokens[self.at+1]==("symbol","+")):
            # General concatenation is intentionally limited to two
            # literal/variable spans, not two scratch-backed functions.
            self.string(cap);self.require("symbol","+");self.string(cap);self.end()
            self.p.push(header);self.p.push(cap);self.p.concat_strings();return
        self.string_operand(cap,append)
        self.end()
        self.p.push(header);self.p.push(cap)
        if append:self.p.push(header);self.p.mload()
        else:self.p.push(0)
        self.p.string_copy()
    def buffer(self,cap):
        k,v=self.take()
        if k!="name" or v not in self.arrays:raise BasicError("declared array required")
        base,n=self.arrays[v];self.p.push(base);self.comma();self.expression()
        self.p.check_range(min(cap,n),inclusive=True)
    def statement(self):
        k,word=self.peek()
        if k=="name" and word in ("LABEL","LABELU","LABELBUF","TEXTVIEW","BUTTON"):
            if self.section not in ("TEXT","GUI","BOTH"):raise BasicError("UI statements require DRAW block")
            self.take()
            if word=="BUTTON":
                if self.section not in ("GUI","BOTH"):raise BasicError("BUTTON is GUI only; DRAW BOTH must guard by DISPLAYMODE")
                self.args(5);self.comma();self.string(80);self.end();self.p.sys(38)
            elif word=="TEXTVIEW":
                self.args(4);self.comma()
                if self.peek()[0] in ("string","strname"):self.string(1024)
                else:self.buffer(1024)
                self.comma();self.expression();self.end();self.p.sys(37)
            else:
                self.args(2);self.comma()
                if word=="LABELBUF":
                    self.buffer(80);self.end();self.p.sys(36)
                elif word=="LABEL" and self.peek()[0] in ("string","strname"):
                    self.string(80);self.end();self.p.sys(36)
                else:
                    self.expression();self.end();self.p.numeric_label(word=="LABEL")
            return
        self.accept("name","LET")
        token=self.take()
        if token[0]=="strname":self.string_assignment(token[1]);return
        name=valid_name(token)
        if name in self.arrays:
            self.address(name);self.require("symbol","=");self.expression();self.end();self.p.mstore()
        elif name in self.variables:
            self.require("symbol","=");self.expression();self.end();self.p.store(self.variables[name])
        else:raise BasicError("DIM declaration required")

def compile_app(source,*,budget=32767,compact_bounds=False,compact_formatter=False,fast_formatter=False):
    if type(budget) is not int or not 1<=budget<=32767:raise BasicError("budget 1..32767 required")
    if not isinstance(source,str) or len(source)>16384 or any(not(c in "\t\r\n" or 32<=ord(c)<=126) for c in source):
        raise BasicError("source must be ASCII text, at most 16384 bytes")
    rows=[];total=0
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip(" \t")
        if not line or line.startswith("'") or re.match(r'^REM(?:[ \t]|$)',line,re.IGNORECASE):continue
        try:
            tokens=tokenize(line);total+=len(tokens)
            if total>4096:raise BasicError("source complexity limit")
            rows.append((number,tokens))
        except ValueError as exc:raise BasicError(f"line {number}: {exc}") from exc
    if not rows or len(rows[0][1])!=2 or rows[0][1][0]!=("name","APP") or rows[0][1][1][1] not in PROFILES:
        raise BasicError("first statement must be APP TEXT, GUI or BOTH")
    flags=PROFILES[rows[0][1][1][1]]
    p=AppProgram(compact_bounds=compact_bounds,compact_formatter=compact_formatter,fast_formatter=fast_formatter);scalars={};arrays={};strings={};buffers={};sections={}
    has_step=any(("name","STEP") in tokens for _,tokens in rows)
    mem=10 if has_step else 6 # formatter (0..5), optional per-loop step (6..9)
    i=1
    while i<len(rows) and rows[i][1][0]==("name","DIM"):
        num,tokens=rows[i]
        try:
            parser=Line(tokens,p,scalars,arrays,strings,"DIM",buffers)
            parser.require("name","DIM");token=parser.take()
            if token[0]=="strname":
                name=token[1]
                if len(name)>33 or name in ("CHR$","LEFT$") or name[:-1] in KEYWORDS:raise BasicError("invalid or reserved string identifier")
                if name in buffers:raise BasicError("duplicate DIM")
                parser.require("symbol","(");k,v=parser.take()
                if k!="number" or len(v)>4 or not 1<=int(v)<=1024:raise BasicError("string capacity 1..1024 required")
                n=int(v);parser.require("symbol",")")
                if mem+1+n>MAX_MEMORY:raise BasicError("string memory capacity")
                buffers[name]=(mem,n);mem+=1+n;parser.end();i+=1;continue
            name=valid_name(token)
            if name in scalars or name in arrays:raise BasicError("duplicate DIM")
            if parser.accept("symbol","("):
                k,v=parser.take()
                if k!="number" or len(v)>4 or not 1<=int(v)<=1024:raise BasicError("array size 1..1024 required")
                n=int(v);parser.require("symbol",")")
                if mem+n>MAX_MEMORY:raise BasicError("array memory capacity")
                arrays[name]=(mem,n);mem+=n
            else:
                if len(scalars)>=MAX_SCALARS:raise BasicError("52 scalar variable capacity")
                scalars[name]=len(scalars)
            parser.end()
        except ValueError as exc:raise BasicError(f"line {num}: {exc}") from exc
        i+=1
    drawing=False
    while i<len(rows):
        num,tokens=rows[i]
        if len(tokens)!=2 or tokens[0] not in (("name","ON"),("name","DRAW")) or tokens[1][0]!="name":
            raise BasicError(f"line {num}: expected ON or DRAW section")
        kind=tokens[0][1];name=tokens[1][1]
        if kind=="ON":
            if drawing or name not in EVENTS or (name=="ACTION" and not flags&GUI):raise BasicError(f"line {num}: invalid event section")
        else:
            drawing=True
            if name=="BOTH":
                if flags!=BOTH:raise BasicError(f"line {num}: DRAW BOTH requires APP BOTH")
            elif name not in ("TEXT","GUI") or not flags&PROFILES[name]:raise BasicError(f"line {num}: invalid DRAW section")
        key=(kind,name)
        if key in sections:raise BasicError(f"line {num}: duplicate section")
        end="ENDON" if kind=="ON" else "ENDDRAW"
        start=i+1;i=start
        while i<len(rows) and rows[i][1]!=[("name",end)]:
            if rows[i][1][0] in (("name","ON"),("name","DRAW"),("name","ENDON"),("name","ENDDRAW")):
                raise BasicError(f"line {rows[i][0]}: expected {end}")
            i+=1
        if i==len(rows):raise BasicError(f"line {num}: missing {end}")
        sections[key]=rows[start:i]
        i+=1
    shared=("DRAW","BOTH") in sections
    if shared and (("DRAW","TEXT") in sections or ("DRAW","GUI") in sections):
        raise BasicError("DRAW BOTH cannot be mixed with DRAW TEXT or DRAW GUI")
    for mode in ("TEXT","GUI"):
        if not shared and flags&PROFILES[mode] and ("DRAW",mode) not in sections:raise BasicError(f"missing DRAW {mode}")
    # Deduplicated literal storage, initialized on START only and inaccessible
    # to source arrays. Compile-time limits fail before executable creation.
    for num,tokens in rows:
        for t in tokens:
            if t[0]=="string":
                try:s=literal(t)
                except BasicError as exc:raise BasicError(f"line {num}: {exc}") from exc
                if s not in strings:
                    if mem+len(s)>MAX_MEMORY:raise BasicError(f"line {num}: literal memory capacity")
                    strings[s]=mem;mem+=len(s)
    def emit_block(body,section,pos=0,depth=0,for_depth=0,stops=()):
        if depth>32:raise BasicError("control nesting limit")
        while pos<len(body):
            num,tokens=body[pos];marker=tokens[0][1] if tokens[0][0]=="name" else ""
            if marker in ("ELSE","ENDIF","WEND","NEXT"):
                if marker not in stops:raise BasicError(f"line {num}: unexpected {marker}")
                if marker!="NEXT" and len(tokens)!=1:raise BasicError(f"line {num}: unexpected trailing tokens")
                return pos,marker
            try:
                line=Line(tokens,p,scalars,arrays,strings,section,buffers)
                if line.accept("name","IF"):
                    line.condition();line.require("name","THEN");line.end();skip=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("ELSE","ENDIF"))
                    if marker=="ELSE":
                        done=p.jump();p.patch(skip)
                        pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("ENDIF",))
                        if marker!="ENDIF":raise BasicError("missing ENDIF")
                        p.patch(done)
                    elif marker=="ENDIF":p.patch(skip)
                    else:raise BasicError("missing ENDIF")
                elif line.accept("name","WHILE"):
                    start=p.position();line.condition();line.end();done=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("WEND",))
                    if marker!="WEND":raise BasicError("missing WEND")
                    p.jump(start);p.patch(done)
                elif line.accept("name","FOR"):
                    if for_depth>=MAX_FOR:raise BasicError("FOR nesting limit 4")
                    name=valid_name(line.take())
                    if name not in scalars:raise BasicError("FOR requires DIM scalar")
                    v=scalars[name];bound=52+for_depth
                    line.require("symbol","=");line.expression();p.store(v)
                    line.require("name","TO");line.expression();p.store(bound)
                    explicit=line.accept("name","STEP")
                    if explicit:
                        step_slot=6+for_depth
                        p.push(step_slot);line.expression();p.mstore()
                        def step():p.push(step_slot);p.mload()
                        step();zero=p.jump_if_zero();valid=p.jump()
                        p.patch(zero);p.fault_memory();p.patch(valid)
                    line.end()
                    start=p.position()
                    if explicit:
                        step();p.push(0);p.compare("<");positive=p.jump_if_zero()
                        p.load(v);p.load(bound);p.compare(">=");test=p.jump()
                        p.patch(positive);p.load(v);p.load(bound);p.compare("<=");p.patch(test)
                    else:p.load(v);p.load(bound);p.compare("<=")
                    done=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth+1,("NEXT",))
                    if marker!="NEXT":raise BasicError("missing NEXT")
                    if body[pos][1]!=[("name","NEXT"),("name",name)]:raise BasicError("NEXT variable mismatch")
                    if explicit:
                        # Preserve the last actual loop value, never wrap
                        # across the signed boundary or advance beyond bound.
                        p.load(v);step();p.add();p.store(56)
                        step();p.push(0);p.compare("<");positive=p.jump_if_zero()
                        loop_exits=[]
                        for left,right,relation in ((v,bound,">"),(56,v,"<"),(56,bound,">=")):
                            p.load(left);p.load(right);p.compare(relation);loop_exits.append(p.jump_if_zero())
                        advance=p.jump();p.patch(positive)
                        for left,right,relation in ((v,bound,"<"),(56,v,">"),(56,bound,"<=")):
                            p.load(left);p.load(right);p.compare(relation);loop_exits.append(p.jump_if_zero())
                        p.patch(advance);p.load(56);p.store(v);p.jump(start)
                        for fix in loop_exits:p.patch(fix)
                    else:
                        # Existing implicit STEP 1 remains byte-identical.
                        p.load(v);p.load(bound);p.compare("<");last=p.jump_if_zero()
                        p.load(v);p.push(1);p.add();p.store(v);p.jump(start);p.patch(last)
                    p.patch(done)
                else:line.statement()
            except ValueError as exc:raise BasicError(f"line {num}: {exc}") from exc
            pos+=1
        return pos,None
    # Distinct profile entries, shared event logic and persistent locals.
    te=ge=65535;entry=[]
    if flags&TEXT:te=p.position();entry.append(p.jump())
    if flags&GUI:ge=p.position();entry.append(p.jump())
    for fix in entry:p.patch(fix)
    if strings:
        p.sys(32);initialize=p.jump_if_zero();skip=p.jump();p.patch(initialize)
        for s,addr in strings.items():
            for j,c in enumerate(s):p.push(addr+j);p.push(ord(c));p.mstore()
        p.patch(skip)
    for name,value in EVENTS.items():
        key=("ON",name)
        if key in sections:
            p.sys(32);p.push(value);p.compare("==");skip=p.jump_if_zero()
            emit_block(sections[key],name);p.patch(skip)
    p.sys(35)
    if shared:
        emit_block(sections[("DRAW","BOTH")],"BOTH")
    elif flags==BOTH:
        p.sys(34);p.push(TEXT);p.compare("==");gui=p.jump_if_zero()
        emit_block(sections[("DRAW","TEXT")],"TEXT");seal=p.jump();p.patch(gui)
        emit_block(sections[("DRAW","GUI")],"GUI");p.patch(seal)
    else:
        mode="TEXT" if flags==TEXT else "GUI"
        emit_block(sections[("DRAW",mode)],mode)
    p.sys(39);p._emit(21)
    return p.finish(flags,te,ge,mem,budget)

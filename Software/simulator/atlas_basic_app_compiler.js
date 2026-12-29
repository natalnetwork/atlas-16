/* Atlas BASIC App 0.10 browser-host crosscompiler. Source -> ATX3 bytes.
 * Language semantics mirror the independently tested Python SDK compiler.
 * This is a PC/browser tool, not a native guest compiler or source evaluator.
 */
(function(root){
"use strict";
const TEXT=1,GUI=2,BOTH=3,PROFILES={TEXT,GUI,BOTH};
const EVENTS={START:0,KEY:1,ACTION:2,MODE:3};
const CONSTANTS={...PROFILES,...EVENTS,TRUE:65535,FALSE:0},QUERIES={EVENTKIND:32,EVENTVALUE:33,DISPLAYMODE:34};
const KEYWORDS=new Set([...Object.keys(CONSTANTS),...Object.keys(QUERIES),..."APP DIM ON ENDON DRAW ENDDRAW IF THEN ELSE ENDIF WHILE WEND FOR TO NEXT LET REM AND OR XOR NOT LABEL LABELU LABELBUF TEXTVIEW BUTTON STEP EXIT PRINT PRINTU PUTC OSVERSION OSABIVER OSCAPS ABIVERSION CAPABILITIES GFXWIDTH GFXHEIGHT GFXCLEAR FILLRECT PRESENT".split(" ")]);
const TOKEN=/("(?:[^"\r\n]|"")*")|([0-9]+)|([A-Za-z][A-Za-z0-9_]*\$)|([A-Za-z][A-Za-z0-9_]*)|(<=|>=|<>|[<>=()+,\-*/])/y;
const MAX_SCALARS=52,MAX_FOR=4,MAX_MEMORY=2048,MAX_CODE=1018;
const fail=msg=>{throw new Error(msg);};
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
function tokenize(line){
    const tokens=[];let at=0;
    while(at<line.length){
        if(line[at]===" "||line[at]==="\t"){at++;continue;}
        TOKEN.lastIndex=at;
        const m=TOKEN.exec(line);
        if(!m)fail("invalid token at column "+(at+1));
        const k=m[1]!==undefined?"string":m[2]!==undefined?"number":m[3]!==undefined?"strname":m[4]!==undefined?"name":"symbol";
        tokens.push([k,k==="name"||k==="strname"?m[0].toUpperCase():m[0]]);at=TOKEN.lastIndex;
        if(tokens.length>4096)fail("source complexity limit");
    }
    return tokens;
}
function literal(t){
    if(t[0]!=="string")fail("literal string required");
    const s=t[1].slice(1,-1).replace(/""/g,'"');
    if(s.length>1024||/[^ -~]/.test(s))fail("printable ASCII literal limit 1024");
    return s;
}
function validName(t){
    const [k,n]=t;if(k!=="name"||n.length>32||KEYWORDS.has(n))fail("invalid or reserved identifier");
    return n;
}
class Program{
    constructor(){this.ins=[];this.unpatched=new Set();this.calls=[];this.divCalls=[];this.stringCalls=[];this.valCalls=[];this.compareCalls=[];this.concatCalls=[];this.caseCalls=[[],[]];}
    emit(op,arg=0){if(this.ins.length>=MAX_CODE)fail("ATX3 instruction limit (1018)");this.ins.push([op,arg]);}
    push(v){if(!Number.isInteger(v)||v<0||v>65535)fail("16-bit word required");this.emit(1,v);}
    load(n){if(!Number.isInteger(n)||n<0||n>=64)fail("local variable limit");this.emit(15,n);}
    store(n){if(!Number.isInteger(n)||n<0||n>=64)fail("local variable limit");this.emit(16,n);}
    add(){this.emit(5);}sub(){this.emit(6);}
    and(){this.emit(7);}or(){this.emit(8);}xor(){this.emit(9);}not(){this.emit(10);}
    sys(n){this.emit(18,n);}dup(){this.emit(3);}drop(){this.emit(2);}
    mload(){this.emit(19);}mstore(){this.emit(20);}
    compare(rel){
        if(rel==="=="||rel==="!="){this.emit(11);if(rel==="!=")this.emit(10);}
        else if(["<",">","<=",">="].includes(rel)){
            if(rel===">"||rel==="<=")this.emit(4);
            this.emit(12);if(rel==="<="||rel===">=")this.emit(10);
        }else fail("unknown comparison");
    }
    position(){return this.ins.length;}
    branch(op,target){
        const p=this.position();
        if(target===undefined){this.emit(op,65535);this.unpatched.add(p);}
        else{if(!Number.isInteger(target)||target<0||target>=1020)fail("branch target out of range");this.emit(op,target);}
        return p;
    }
    jump(t){return this.branch(13,t);}
    jz(t){return this.branch(14,t);}
    patch(p,t=this.position()){
        if(!this.unpatched.has(p)||!Number.isInteger(t)||t<0||t>=1020)fail("invalid branch fixup");
        this.ins[p][1]=t;this.unpatched.delete(p);
    }
    faultMemory(){this.push(65535);this.mload();this.drop();}
    checkRange(n,inclusive=false){
        this.dup();this.push(0);this.compare("<");const nonnegative=this.jz();
        this.faultMemory();this.patch(nonnegative);
        this.dup();this.push(n);this.compare(inclusive?"<=":"<");
        const fault=this.jz(),done=this.jump();
        this.patch(fault);this.faultMemory();this.patch(done);
    }
    mul(){
        const [x,y,mask,result]=[56,57,58,59];
        this.store(y);this.store(x);this.push(1);this.store(mask);
        this.push(0);this.store(result);
        const loop=this.position();
        this.load(mask);const done=this.jz();
        this.load(y);this.load(mask);this.and();const skip=this.jz();
        this.load(result);this.load(x);this.add();this.store(result);this.patch(skip);
        for(const loc of [x,mask]){this.load(loc);this.dup();this.add();this.store(loc);}
        this.jump(loop);this.patch(done);this.load(result);
    }
    div(remainder=false){
        const id=this.divCalls.length+1+(remainder?32768:0);
        this.push(id);this.store(62);const call=this.jump();
        this.divCalls.push([call,id,this.position()]);
    }
    emitDivider(){
        if(!this.divCalls.length)return;
        const target=this.position();
        for(const [call] of this.divCalls)this.patch(call,target);
        const [x,y,rem,quo,rounds,sign,ret]=[56,57,58,59,60,61,62];
        const hasMod=this.divCalls.some(([,id])=>id>=32768),dividendSign=63;
        this.store(y);this.store(x);
        if(hasMod){this.load(x);this.push(0);this.compare("<");this.store(dividendSign);}
        this.load(y);let zero=this.jz(),nonzero=this.jump();
        this.patch(zero);this.faultMemory();this.patch(nonzero);
        this.push(0);this.store(sign);
        for(const loc of [x,y]){
            this.load(loc);this.push(0);this.compare("<");let positive=this.jz();
            this.push(0);this.load(loc);this.sub();this.store(loc);
            this.load(sign);this.not();this.store(sign);this.patch(positive);
        }
        this.push(0);this.store(rem);this.push(0);this.store(quo);
        this.push(16);this.store(rounds);
        const loop=this.position();
        this.load(rem);this.dup();this.add();this.store(rem);
        this.load(x);this.push(0);this.compare("<");const noBit=this.jz();
        this.load(rem);this.push(1);this.add();this.store(rem);this.patch(noBit);
        for(const loc of [x,quo]){this.load(loc);this.dup();this.add();this.store(loc);}
        this.load(rem);this.push(32768);this.xor();
        this.load(y);this.push(32768);this.xor();this.compare(">=");const skip=this.jz();
        this.load(rem);this.load(y);this.sub();this.store(rem);
        this.load(quo);this.push(1);this.add();this.store(quo);this.patch(skip);
        this.load(rounds);this.push(1);this.sub();this.dup();this.store(rounds);
        const done=this.jz();this.jump(loop);this.patch(done);
        let resultReady;
        if(hasMod){
            this.load(ret);this.push(0);this.compare("<");const quotient=this.jz();
            this.load(dividendSign);const nonnegative=this.jz();
            this.push(0);this.load(rem);this.sub();const remReady=this.jump();
            this.patch(nonnegative);this.load(rem);this.patch(remReady);
            resultReady=this.jump();this.patch(quotient);
        }
        this.load(sign);const positive=this.jz();
        this.push(0);this.load(quo);this.sub();const ready=this.jump();
        this.patch(positive);this.load(quo);this.patch(ready);
        if(hasMod)this.patch(resultReady);
        for(const [,id,where] of this.divCalls){
            this.load(ret);this.push(id);this.compare("==");const next=this.jz();
            this.jump(where);this.patch(next);
        }
        this.faultMemory();this.emit(21);
    }
    numericString(signed=true){
        this.store(60);this.push(Number(signed));this.store(59);
        const id=this.calls.length+1;
        this.push(id);this.store(58);const call=this.jump();
        this.calls.push([call,id,this.position()]);
    }
    numericLabel(signed){this.numericString(signed);this.sys(36);}
    valString(){
        const id=this.valCalls.length+1;
        this.push(id);this.store(63);const call=this.jump();
        this.valCalls.push([call,id,this.position()]);
    }
    compareStrings(){
        const id=this.compareCalls.length+1;
        this.push(id);this.store(63);const call=this.jump();
        this.compareCalls.push([call,id,this.position()]);
    }
    concatStrings(){
        const id=this.concatCalls.length+1;
        this.push(id);this.store(63);const call=this.jump();
        this.concatCalls.push([call,id,this.position()]);
    }
    emitStringConcat(){
        if(!this.concatCalls.length)return;
        const target=this.position();
        for(const [call] of this.concatCalls)this.patch(call,target);
        const [a,na,b,nb,dest,cap,index,ret]=[56,57,58,59,60,61,62,63];
        for(const loc of [cap,dest,nb,b,na,a])this.store(loc);
        for(const loc of [na,nb]){this.load(loc);this.checkRange(1024,true);this.drop();}
        this.load(na);this.load(nb);this.add();this.load(cap);this.compare("<=");
        const bad=this.jz(),ok=this.jump();this.patch(bad);this.faultMemory();this.patch(ok);
        this.load(nb);this.store(index);
        const suffix=this.position();this.load(index);const suffixDone=this.jz();
        this.load(index);this.push(1);this.sub();this.store(index);
        this.load(dest);this.push(1);this.add();this.load(na);this.add();this.load(index);this.add();
        this.load(b);this.load(index);this.add();this.mload();this.mstore();
        this.jump(suffix);this.patch(suffixDone);
        this.push(0);this.store(index);
        const prefix=this.position();this.load(index);this.load(na);this.compare("<");const prefixDone=this.jz();
        this.load(dest);this.push(1);this.add();this.load(index);this.add();
        this.load(a);this.load(index);this.add();this.mload();this.mstore();
        this.load(index);this.push(1);this.add();this.store(index);this.jump(prefix);this.patch(prefixDone);
        this.load(dest);this.load(na);this.load(nb);this.add();this.mstore();
        for(const [,id,where] of this.concatCalls){
            this.load(ret);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(where);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    emitStringCompare(){
        if(!this.compareCalls.length)return;
        const target=this.position();
        for(const [call] of this.compareCalls)this.patch(call,target);
        const [a,na,b,nb,ca,cb,ret]=[56,57,58,59,60,61,63];
        for(const loc of [nb,b,na,a])this.store(loc);
        const loop=this.position();
        this.load(na);const leftEnd=this.jz();
        this.load(nb);const rightEnd=this.jz();
        this.load(a);this.mload();this.store(ca);
        this.load(b);this.mload();this.store(cb);
        this.load(ca);this.load(cb);this.compare("==");const diff=this.jz();
        for(const [addr,length] of [[a,na],[b,nb]]){
            this.load(addr);this.push(1);this.add();this.store(addr);
            this.load(length);this.push(1);this.sub();this.store(length);
        }
        this.jump(loop);
        this.patch(diff);
        this.load(ca);this.load(cb);this.compare("<");const greater=this.jz();
        const less=this.jump();
        this.patch(leftEnd);this.load(nb);const equal=this.jz();
        this.patch(less);this.push(65535);const lessDone=this.jump();
        this.patch(rightEnd);this.patch(greater);this.push(1);const greaterDone=this.jump();
        this.patch(equal);this.push(0);
        this.patch(lessDone);this.patch(greaterDone);
        for(const [,id,where] of this.compareCalls){
            this.load(ret);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(where);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    emitValParser(){
        if(!this.valCalls.length)return;
        const target=this.position();
        for(const [call] of this.valCalls)this.patch(call,target);
        const [ptr,remaining,mag,sign,digit,seen,ret]=[56,57,58,59,60,61,63];
        this.store(remaining);this.store(ptr);
        for(const loc of [mag,sign,seen]){this.push(0);this.store(loc);}
        const ensure=()=>{const bad=this.jz(),ok=this.jump();this.patch(bad);this.faultMemory();this.patch(ok);};
        const readchar=()=>{this.load(ptr);this.mload();};
        const advance=()=>{this.load(ptr);this.push(1);this.add();this.store(ptr);
            this.load(remaining);this.push(1);this.sub();this.store(remaining);};
        const leading=this.position();
        this.load(remaining);ensure();
        readchar();this.push(32);this.compare("==");const notSpace=this.jz();
        advance();this.jump(leading);this.patch(notSpace);
        readchar();this.push(45);this.compare("==");const notMinus=this.jz();
        this.push(1);this.store(sign);advance();const begin=this.jump();
        this.patch(notMinus);
        readchar();this.push(43);this.compare("==");const notPlus=this.jz();
        advance();this.patch(notPlus);this.patch(begin);
        const parse=this.position();
        this.load(remaining);const endDigits=this.jz();
        readchar();this.store(digit);
        this.load(digit);this.push(32);this.compare("==");const notTrailing=this.jz(),trailing=this.jump();
        this.patch(notTrailing);
        this.load(digit);this.push(48);this.compare(">=");ensure();
        this.load(digit);this.push(57);this.compare("<=");ensure();
        this.load(digit);this.push(48);this.sub();this.store(digit);
        this.load(mag);this.checkRange(3276,true);this.drop();
        this.load(mag);this.push(3276);this.compare("==");const skip=this.jz();
        this.load(digit);this.push(7);this.load(sign);this.add();this.compare("<=");ensure();this.patch(skip);
        this.load(mag);this.dup();this.add();
        this.load(mag);for(let i=0;i<3;i++){this.dup();this.add();}
        this.add();this.load(digit);this.add();this.store(mag);
        this.push(1);this.store(seen);advance();this.jump(parse);
        this.patch(trailing);const tail=this.position();
        this.load(remaining);const endTail=this.jz();
        readchar();this.push(32);this.compare("==");ensure();advance();this.jump(tail);
        this.patch(endDigits);this.patch(endTail);
        this.load(seen);ensure();
        this.load(sign);const positive=this.jz();
        this.push(0);this.load(mag);this.sub();const ready=this.jump();
        this.patch(positive);this.load(mag);this.patch(ready);
        for(const [,id,where] of this.valCalls){
            this.load(ret);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(where);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    emitFormatter(){
        if(!this.calls.length)return;
        const target=this.position();
        for(const [call] of this.calls)this.patch(call,target);
        const [residue,digit,len,started]=[60,61,62,63];
        const appendDigit=()=>{
            this.load(len);this.load(digit);this.push(48);this.add();this.mstore();
            this.load(len);this.push(1);this.add();this.store(len);
        };
        this.push(0);this.store(len);this.push(0);this.store(started);
        this.load(59);const unsigned=this.jz();
        this.load(residue);this.push(0);this.compare("<");const positive=this.jz();
        this.push(0);this.push(45);this.mstore();this.push(1);this.store(len);
        this.push(0);this.load(residue);this.sub();this.store(residue);
        this.patch(unsigned);this.patch(positive);
        for(const power of [10000,1000,100,10,1]){
            this.push(0);this.store(digit);const loop=this.position();
            this.load(residue);this.push(0x8000);this.xor();
            this.push(power^0x8000);this.compare(">=");const done=this.jz();
            this.load(residue);this.push(power);this.sub();this.store(residue);
            this.load(digit);this.push(1);this.add();this.store(digit);this.jump(loop);this.patch(done);
            let skip=null;
            if(power!==1){this.load(started);this.load(digit);this.or();skip=this.jz();}
            appendDigit();this.push(1);this.store(started);
            if(skip!==null)this.patch(skip);
        }
        this.push(0);this.load(len);
        for(const [,id,ret] of this.calls){
            this.load(58);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(ret);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    stringCopy(){
        const id=this.stringCalls.length+1;
        this.push(id);this.store(63);const call=this.jump();
        this.stringCalls.push([call,id,this.position()]);
    }
    caseString(upper){
        const calls=this.caseCalls[upper?1:0],id=calls.length+1;
        this.push(id);this.store(63);const call=this.jump();
        calls.push([call,id,this.position()]);
    }
    emitCaseCopier(upper){
        const calls=this.caseCalls[upper?1:0];if(!calls.length)return;
        const target=this.position();
        for(const [call] of calls)this.patch(call,target);
        const [src,length,dest,cap,orig,ret]=[56,57,58,59,60,63];
        for(const loc of [cap,dest,length,src])this.store(loc);
        this.load(length);this.checkRange(1024,true);this.drop();
        this.load(length);this.load(cap);this.compare("<=");
        const bad=this.jz(),valid=this.jump();this.patch(bad);this.faultMemory();this.patch(valid);
        this.load(length);this.store(orig);
        this.load(dest);this.push(1);this.add();this.store(dest);
        const loop=this.position();this.load(length);const done=this.jz();
        this.load(dest);this.load(src);this.mload();
        this.dup();this.push(upper?97:65);this.sub();this.push(32768);this.xor();
        this.push(32794);this.compare("<");const outside=this.jz();
        this.push(upper?65504:32);this.add();
        this.patch(outside);this.mstore();
        for(const loc of [src,dest,length]){
            this.load(loc);this.push(1);if(loc===length)this.sub();else this.add();this.store(loc);
        }
        this.jump(loop);this.patch(done);
        this.load(dest);this.load(orig);this.sub();this.push(1);this.sub();this.load(orig);this.mstore();
        for(const [,id,where] of calls){
            this.load(ret);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(where);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    emitStringCopier(){
        if(!this.stringCalls.length)return;
        const target=this.position();
        for(const [call] of this.stringCalls)this.patch(call,target);
        const [src,length,dest,cap,offset,index,ret]=[56,57,58,59,60,61,63];
        for(const loc of [offset,cap,dest,length,src])this.store(loc);
        for(const loc of [offset,length]){this.load(loc);this.checkRange(1024,true);this.drop();}
        this.load(offset);this.load(length);this.add();this.load(cap);this.compare("<=");
        const bad=this.jz(),valid=this.jump();this.patch(bad);this.faultMemory();this.patch(valid);
        this.push(0);this.store(index);
        const loop=this.position();this.load(index);this.load(length);this.compare("<");const done=this.jz();
        this.load(dest);this.push(1);this.add();this.load(offset);this.add();this.load(index);this.add();
        this.load(src);this.load(index);this.add();this.mload();this.mstore();
        this.load(index);this.push(1);this.add();this.store(index);this.jump(loop);this.patch(done);
        this.load(dest);this.load(offset);this.load(length);this.add();this.mstore();
        for(const [,id,where] of this.stringCalls){
            this.load(ret);this.push(id);this.compare("==");const skip=this.jz();
            this.jump(where);this.patch(skip);
        }
        this.faultMemory();this.emit(21);
    }
    finish(flags,te,ge,mem,budget){
        this.emitDivider();this.emitValParser();this.emitStringCompare();this.emitStringConcat();this.emitFormatter();this.emitStringCopier();this.emitCaseCopier(true);this.emitCaseCopier(false);
        if(this.unpatched.size||this.ins.some(([op,arg])=>(op===13||op===14)&&arg>=this.ins.length))fail("invalid branch fixup");
        if(this.ins.length<1||this.ins.length>MAX_CODE||mem<1||mem>MAX_MEMORY)fail("ATX3 capacity");
        const data=new Uint8Array(24+4*this.ins.length),v=new DataView(data.buffer);
        data.set([65,84,88,51]);
        [3,24,this.ins.length,flags,te,ge,mem,budget,0,0].forEach((w,i)=>v.setUint16(4+2*i,w,true));
        this.ins.forEach(([op,arg],i)=>{v.setUint16(24+4*i,op,true);v.setUint16(26+4*i,arg,true);});
        return data;
    }
}
class Line{
    constructor(tokens,p,scalars,arrays,strings,section,buffers=new Map()){Object.assign(this,{tokens,p,scalars,arrays,strings,section,buffers,at:0});}
    peek(){return this.tokens[this.at]||["end",""];}
    take(){const t=this.peek();if(t[0]==="end")fail("unexpected end of line");this.at++;return t;}
    accept(k,v){const t=this.peek();if(t[0]===k&&t[1]===v){this.at++;return true;}return false;}
    require(k,v){if(!this.accept(k,v))fail("expected "+v);}
    end(){if(this.peek()[0]!=="end")fail("unexpected trailing token");}
    expression(depth=0){this.xorExpr(depth);while(this.accept("name","OR")){this.xorExpr(depth);this.p.or();}}
    xorExpr(depth){this.andExpr(depth);while(this.accept("name","XOR")){this.andExpr(depth);this.p.xor();}}
    andExpr(depth){this.addExpr(depth);while(this.accept("name","AND")){this.addExpr(depth);this.p.and();}}
    addExpr(depth){this.mulExpr(depth);while(this.peek()[0]==="symbol"&&["+","-"].includes(this.peek()[1])){const op=this.take()[1];this.mulExpr(depth);if(op==="+")this.p.add();else this.p.sub();}}
    mulExpr(depth){this.factor(depth);while((this.peek()[0]==="symbol"&&["*","/"].includes(this.peek()[1]))||(this.peek()[0]==="name"&&this.peek()[1]==="MOD")){const op=this.take()[1];this.factor(depth);if(op==="*")this.p.mul();else this.p.div(op==="MOD");}}
    address(name,depth=0){
        if(!this.arrays.has(name))fail("declared array required");
        const [base,n]=this.arrays.get(name);
        this.require("symbol","(");this.expression(depth+1);this.require("symbol",")");
        this.p.checkRange(n);this.p.push(base);this.p.add();
    }
    factor(depth){
        if(depth>48)fail("expression nesting limit");
        if(this.accept("symbol","-")){this.p.push(0);this.factor(depth+1);this.p.sub();}
        else if(this.accept("name","NOT")){this.factor(depth+1);this.p.not();}
        else if(this.accept("symbol","(")){this.expression(depth+1);this.require("symbol",")");}
        else{
            const [k,v]=this.take();
            if(k==="number"){if(v.length>5||Number(v)>65535)fail("16-bit decimal word required");this.p.push(Number(v));}
            else if(k==="name"){
                if(own(CONSTANTS,v))this.p.push(CONSTANTS[v]);
                else if(own(QUERIES,v)){this.require("symbol","(");this.require("symbol",")");this.p.sys(QUERIES[v]);}
                else if(["LEN","ASC","VAL"].includes(v)&&eq(this.peek(),"symbol","(")&&this.tokens[this.at+1]?.[0]==="strname"){
                    this.require("symbol","(");const [header]=this.stringVariable(this.take());this.require("symbol",")");
                    if(v==="LEN"){this.p.push(header);this.p.mload();}
                    else if(v==="VAL"){this.p.push(header+1);this.p.push(header);this.p.mload();this.p.valString();}
                    else{
                        this.p.push(header);this.p.mload();const empty=this.p.jz(),ok=this.p.jump();
                        this.p.patch(empty);this.p.faultMemory();this.p.patch(ok);this.p.push(header+1);this.p.mload();
                    }
                }
                else if(this.scalars.has(v))this.p.load(this.scalars.get(v));
                else if(this.arrays.has(v)){this.address(v,depth);this.p.mload();}
                else fail("unknown identifier "+v);
            }else fail("word expression required");
        }
    }
    condition(){
        const map={"=":"==","<>":"!=","<":"<","<=":"<=",">":">",">=":">="};
        if(["string","strname"].includes(this.peek()[0])){
            this.string(1024);const [k,v]=this.take();
            if(k!=="symbol"||!own(map,v))fail("string comparison relation required");
            this.string(1024);this.p.compareStrings();this.p.push(0);this.p.compare(map[v]);
        }else{
            this.expression();const [k,v]=this.peek();
            if(k==="symbol"&&own(map,v)){this.take();this.expression();this.p.compare(map[v]);}
        }
    }
    comma(){this.require("symbol",",");}
    args(n){for(let i=0;i<n;i++){if(i)this.comma();this.expression();}}
    stringVariable(token){
        const [k,v]=token;if(k!=="strname"||!this.buffers.has(v))fail("declared string variable required");
        return this.buffers.get(v);
    }
    string(cap){
        if(this.peek()[0]==="strname"){
            const [header,n]=this.stringVariable(this.take());this.p.push(header+1);this.p.push(header);this.p.mload();
            if(n>cap)this.p.checkRange(cap,true);
        }else{const s=literal(this.take());if(s.length>cap)fail("string exceeds "+cap+" characters");this.p.push(this.strings.get(s));this.p.push(s.length);}
    }
    stringOperand(cap,append=false){
        if(eq(this.peek(),"strname","STR$")&&eq(this.tokens[this.at+1],"symbol","(")){
            this.take();this.require("symbol","(");this.expression();this.require("symbol",")");this.p.numericString();
        }else if(this.accept("strname","CHR$")){
            this.p.push(0);this.require("symbol","(");this.expression();this.require("symbol",")");
            this.p.checkRange(127);
            this.p.dup();this.p.push(32);this.p.compare(">=");const bad=this.p.jz(),ok=this.p.jump();
            this.p.patch(bad);this.p.faultMemory();this.p.patch(ok);this.p.mstore();
            this.p.push(0);this.p.push(1);
        }else if(this.accept("strname","LEFT$")){
            if(append)fail("LEFT$ requires separate assignment");
            this.require("symbol","(");const [header]=this.stringVariable(this.take());this.comma();
            this.p.push(header+1);this.expression();this.require("symbol",")");
            this.p.dup();this.p.push(0);this.p.compare(">=");const bad=this.p.jz(),ok=this.p.jump();
            this.p.patch(bad);this.p.faultMemory();this.p.patch(ok);
            this.p.dup();this.p.push(header);this.p.mload();this.p.compare("<=");const clamp=this.p.jz(),done=this.p.jump();
            this.p.patch(clamp);this.p.drop();this.p.push(header);this.p.mload();this.p.patch(done);
        }else if((eq(this.peek(),"strname","RIGHT$")||eq(this.peek(),"strname","MID$"))&&eq(this.tokens[this.at+1],"symbol","(")){
            const kind=this.take()[1];
            if(append)fail(kind+" requires separate assignment");
            this.require("symbol","(");const [header]=this.stringVariable(this.take());this.comma();
            this.expression();
            if(kind==="MID$"){this.comma();this.expression();}
            this.require("symbol",")");
            const [count,offset,length]=[56,57,58];
            this.p.checkRange(1024,true);this.p.store(count);
            if(kind==="MID$"){
                this.p.push(1);this.p.sub();this.p.checkRange(1024,true);this.p.store(offset);
            }
            this.p.push(header);this.p.mload();this.p.store(length);
            const ensure=()=>{const bad=this.p.jz(),ok=this.p.jump();this.p.patch(bad);this.p.faultMemory();this.p.patch(ok);};
            if(kind==="RIGHT$"){
                this.p.load(count);this.p.load(length);this.p.compare("<=");ensure();
                this.p.load(length);this.p.load(count);this.p.sub();this.p.store(offset);
            }else{
                this.p.load(offset);this.p.load(length);this.p.compare("<=");ensure();
                this.p.load(count);this.p.load(length);this.p.load(offset);this.p.sub();this.p.compare("<=");ensure();
            }
            this.p.push(header+1);this.p.load(offset);this.p.add();this.p.load(count);
        }else if(this.peek()[0]==="strname"){
            const [header]=this.stringVariable(this.take());this.p.push(header+1);this.p.push(header);this.p.mload();
        }else{
            const s=literal(this.take());if(s.length>cap)fail("string exceeds "+cap+" characters");
            this.p.push(this.strings.get(s));this.p.push(s.length);
        }
    }
    stringAssignment(name){
        const [header,cap]=this.stringVariable(["strname",name]);
        this.require("symbol","=");
        if((eq(this.peek(),"strname","UCASE$")||eq(this.peek(),"strname","LCASE$"))&&eq(this.tokens[this.at+1],"symbol","(")){
            const upper=this.take()[1]==="UCASE$";
            this.require("symbol","(");this.string(1024);this.require("symbol",")");this.end();
            this.p.push(header);this.p.push(cap);this.p.caseString(upper);return;
        }
        const append=eq(this.peek(),"strname",name)&&eq(this.tokens[this.at+1],"symbol","+");
        if(append){this.take();this.take();}
        else if(["string","strname"].includes(this.peek()[0])&&eq(this.tokens[this.at+1],"symbol","+")){
            this.string(cap);this.require("symbol","+");this.string(cap);this.end();
            this.p.push(header);this.p.push(cap);this.p.concatStrings();return;
        }
        this.stringOperand(cap,append);this.end();
        this.p.push(header);this.p.push(cap);
        if(append){this.p.push(header);this.p.mload();}else this.p.push(0);
        this.p.stringCopy();
    }
    buffer(cap){const [k,n]=this.take();if(k!=="name"||!this.arrays.has(n))fail("declared array required");const [base,size]=this.arrays.get(n);this.p.push(base);this.comma();this.expression();this.p.checkRange(Math.min(cap,size),true);}
    statement(){
        const [k,word]=this.peek();
        if(k==="name"&&["LABEL","LABELU","LABELBUF","TEXTVIEW","BUTTON"].includes(word)){
            if(!["TEXT","GUI"].includes(this.section))fail("UI statements require DRAW block");
            this.take();
            if(word==="BUTTON"){
                if(this.section!=="GUI")fail("BUTTON is GUI only");
                this.args(5);this.comma();this.string(80);this.end();this.p.sys(38);
            }else if(word==="TEXTVIEW"){
                this.args(4);this.comma();
                if(["string","strname"].includes(this.peek()[0]))this.string(1024);else this.buffer(1024);
                this.comma();this.expression();this.end();this.p.sys(37);
            }else{
                this.args(2);this.comma();
                if(word==="LABELBUF"){this.buffer(80);this.end();this.p.sys(36);}
                else if(word==="LABEL"&&["string","strname"].includes(this.peek()[0])){this.string(80);this.end();this.p.sys(36);}
                else{this.expression();this.end();this.p.numericLabel(word==="LABEL");}
            }
            return;
        }
        this.accept("name","LET");const token=this.take();if(token[0]==="strname"){this.stringAssignment(token[1]);return;}const name=validName(token);
        if(this.arrays.has(name)){this.address(name);this.require("symbol","=");this.expression();this.end();this.p.mstore();}
        else if(this.scalars.has(name)){this.require("symbol","=");this.expression();this.end();this.p.store(this.scalars.get(name));}
        else fail("DIM declaration required");
    }
}
const eq=(t,k,v)=>t&&t[0]===k&&t[1]===v;
function compile(source,{budget=32767}={}){
    if(!Number.isInteger(budget)||budget<1||budget>32767)fail("budget 1..32767 required");
    if(typeof source!=="string"||source.length>16384||/[^\t\r\n -~]/.test(source))fail("source must be ASCII text, at most 16384 bytes");
    const rows=[];let total=0;
    source.split(/\r\n|\r|\n/).forEach((raw,i)=>{
        const line=raw.replace(/^[ \t]+|[ \t]+$/g,"");
        if(!line||line.startsWith("'")||/^REM(?:[ \t]|$)/i.test(line))return;
        try{const tokens=tokenize(line);total+=tokens.length;if(total>4096)fail("source complexity limit");rows.push([i+1,tokens]);}
        catch(e){fail("line "+(i+1)+": "+e.message);}
    });
    if(!rows.length||rows[0][1].length!==2||!eq(rows[0][1][0],"name","APP")||!own(PROFILES,rows[0][1][1][1]))fail("first statement must be APP TEXT, GUI or BOTH");
    const flags=PROFILES[rows[0][1][1][1]],p=new Program(),scalars=new Map(),arrays=new Map(),strings=new Map(),buffers=new Map(),sections=new Map();
    const hasStep=rows.some(([,ts])=>ts.some(t=>eq(t,"name","STEP")));
    let mem=hasStep?10:6,i=1;
    while(i<rows.length&&eq(rows[i][1][0],"name","DIM")){
        const [num,tokens]=rows[i];
        try{
            const q=new Line(tokens,p,scalars,arrays,strings,"DIM",buffers);
            q.require("name","DIM");const token=q.take();
            if(token[0]==="strname"){
                const name=token[1];
                if(name.length>33||["CHR$","LEFT$"].includes(name)||KEYWORDS.has(name.slice(0,-1)))fail("invalid or reserved string identifier");
                if(buffers.has(name))fail("duplicate DIM");
                q.require("symbol","(");const [k,v]=q.take(),n=Number(v);
                if(k!=="number"||v.length>4||n<1||n>1024)fail("string capacity 1..1024 required");
                q.require("symbol",")");if(mem+1+n>MAX_MEMORY)fail("string memory capacity");
                buffers.set(name,[mem,n]);mem+=1+n;q.end();i++;continue;
            }
            const name=validName(token);
            if(scalars.has(name)||arrays.has(name))fail("duplicate DIM");
            if(q.accept("symbol","(")){
                const [k,v]=q.take(),n=Number(v);
                if(k!=="number"||v.length>4||n<1||n>1024)fail("array size 1..1024 required");
                q.require("symbol",")");if(mem+n>MAX_MEMORY)fail("array memory capacity");
                arrays.set(name,[mem,n]);mem+=n;
            }else{if(scalars.size>=MAX_SCALARS)fail("52 scalar variable capacity");scalars.set(name,scalars.size);}
            q.end();
        }catch(e){fail("line "+num+": "+e.message);}
        i++;
    }
    let drawing=false;
    while(i<rows.length){
        const [num,t]=rows[i];
        if(t.length!==2||!["ON","DRAW"].some(v=>eq(t[0],"name",v))||t[1][0]!=="name")fail("line "+num+": expected ON or DRAW section");
        const kind=t[0][1],name=t[1][1],key=kind+" "+name;
        if(kind==="ON"){
            if(drawing||!own(EVENTS,name)||(name==="ACTION"&&!(flags&GUI)))fail("line "+num+": invalid event section");
        }else{drawing=true;if(!["TEXT","GUI"].includes(name)||!(flags&PROFILES[name]))fail("line "+num+": invalid DRAW section");}
        if(sections.has(key))fail("line "+num+": duplicate section");
        const end=kind==="ON"?"ENDON":"ENDDRAW",start=++i;
        while(i<rows.length&&!(rows[i][1].length===1&&eq(rows[i][1][0],"name",end))){
            if(["ON","DRAW","ENDON","ENDDRAW"].some(v=>eq(rows[i][1][0],"name",v)))fail("line "+rows[i][0]+": expected "+end);
            i++;
        }
        if(i===rows.length)fail("line "+num+": missing "+end);
        sections.set(key,rows.slice(start,i));i++;
    }
    for(const mode of ["TEXT","GUI"])if((flags&PROFILES[mode])&&!sections.has("DRAW "+mode))fail("missing DRAW "+mode);
    for(const [num,tokens] of rows){
        for(const t of tokens)if(t[0]==="string"){
            let s;try{s=literal(t);}catch(e){fail("line "+num+": "+e.message);}
            if(!strings.has(s)){if(mem+s.length>MAX_MEMORY)fail("line "+num+": literal memory capacity");strings.set(s,mem);mem+=s.length;}
        }
    }
    function emitBlock(body,section,pos=0,depth=0,forDepth=0,stops=[]){
        if(depth>32)fail("control nesting limit");
        while(pos<body.length){
            const [num,tokens]=body[pos],marker=tokens[0][0]==="name"?tokens[0][1]:"";
            if(["ELSE","ENDIF","WEND","NEXT"].includes(marker)){
                if(!stops.includes(marker))fail("line "+num+": unexpected "+marker);
                if(marker!=="NEXT"&&tokens.length!==1)fail("line "+num+": unexpected trailing tokens");
                return [pos,marker];
            }
            try{
                const line=new Line(tokens,p,scalars,arrays,strings,section,buffers);
                if(line.accept("name","IF")){
                    line.condition();line.require("name","THEN");line.end();const skip=p.jz();
                    let m;[pos,m]=emitBlock(body,section,pos+1,depth+1,forDepth,["ELSE","ENDIF"]);
                    if(m==="ELSE"){const done=p.jump();p.patch(skip);[pos,m]=emitBlock(body,section,pos+1,depth+1,forDepth,["ENDIF"]);if(m!=="ENDIF")fail("missing ENDIF");p.patch(done);}
                    else if(m==="ENDIF")p.patch(skip);else fail("missing ENDIF");
                }else if(line.accept("name","WHILE")){
                    const start=p.position();line.condition();line.end();const done=p.jz();let m;
                    [pos,m]=emitBlock(body,section,pos+1,depth+1,forDepth,["WEND"]);
                    if(m!=="WEND")fail("missing WEND");p.jump(start);p.patch(done);
                }else if(line.accept("name","FOR")){
                    if(forDepth>=MAX_FOR)fail("FOR nesting limit 4");
                    const name=validName(line.take());if(!scalars.has(name))fail("FOR requires DIM scalar");
                    const v=scalars.get(name),bound=52+forDepth;
                    line.require("symbol","=");line.expression();p.store(v);
                    line.require("name","TO");line.expression();p.store(bound);
                    const explicit=line.accept("name","STEP"),stepSlot=6+forDepth;
                    const step=()=>{p.push(stepSlot);p.mload();};
                    if(explicit){
                        p.push(stepSlot);line.expression();p.mstore();
                        step();const zero=p.jz(),valid=p.jump();p.patch(zero);p.faultMemory();p.patch(valid);
                    }
                    line.end();const start=p.position();
                    if(explicit){
                        step();p.push(0);p.compare("<");const positive=p.jz();
                        p.load(v);p.load(bound);p.compare(">=");const test=p.jump();
                        p.patch(positive);p.load(v);p.load(bound);p.compare("<=");p.patch(test);
                    }else{p.load(v);p.load(bound);p.compare("<=");}
                    const done=p.jz();let m;[pos,m]=emitBlock(body,section,pos+1,depth+1,forDepth+1,["NEXT"]);
                    if(m!=="NEXT")fail("missing NEXT");
                    const next=body[pos][1];if(next.length!==2||!eq(next[0],"name","NEXT")||!eq(next[1],"name",name))fail("NEXT variable mismatch");
                    if(explicit){
                        p.load(v);step();p.add();p.store(56);
                        step();p.push(0);p.compare("<");const positive=p.jz(),exits=[];
                        for(const [left,right,rel] of [[v,bound,">"],[56,v,"<"],[56,bound,">="]]){p.load(left);p.load(right);p.compare(rel);exits.push(p.jz());}
                        const advance=p.jump();p.patch(positive);
                        for(const [left,right,rel] of [[v,bound,"<"],[56,v,">"],[56,bound,"<="]]){p.load(left);p.load(right);p.compare(rel);exits.push(p.jz());}
                        p.patch(advance);p.load(56);p.store(v);p.jump(start);for(const fix of exits)p.patch(fix);
                    }else{p.load(v);p.load(bound);p.compare("<");const last=p.jz();p.load(v);p.push(1);p.add();p.store(v);p.jump(start);p.patch(last);}
                    p.patch(done);
                }else line.statement();
            }catch(e){fail("line "+num+": "+e.message);}
            pos++;
        }
        return [pos,null];
    }
    let te=65535,ge=65535;const entry=[];
    if(flags&TEXT){te=p.position();entry.push(p.jump());}
    if(flags&GUI){ge=p.position();entry.push(p.jump());}
    for(const fix of entry)p.patch(fix);
    if(strings.size){
        p.sys(32);const init=p.jz(),skip=p.jump();p.patch(init);
        for(const [s,addr] of strings)for(let j=0;j<s.length;j++){p.push(addr+j);p.push(s.charCodeAt(j));p.mstore();}
        p.patch(skip);
    }
    for(const [name,value] of Object.entries(EVENTS)){
        const key="ON "+name;
        if(sections.has(key)){p.sys(32);p.push(value);p.compare("==");const skip=p.jz();emitBlock(sections.get(key),name);p.patch(skip);}
    }
    p.sys(35);
    if(flags===BOTH){
        p.sys(34);p.push(TEXT);p.compare("==");const gui=p.jz();
        emitBlock(sections.get("DRAW TEXT"),"TEXT");const seal=p.jump();p.patch(gui);
        emitBlock(sections.get("DRAW GUI"),"GUI");p.patch(seal);
    }else{const mode=flags===TEXT?"TEXT":"GUI";emitBlock(sections.get("DRAW "+mode),mode);}
    p.sys(39);p.emit(21);
    return p.finish(flags,te,ge,mem,budget);
}
const api=Object.freeze({compile});
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasBasicAppCompiler=api;
})(globalThis);

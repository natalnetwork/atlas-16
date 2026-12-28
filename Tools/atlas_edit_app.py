"""Assemble AtlasEdit's first ATX3 bytecode app (one document, two frontends).
Shared editing logic uses generic bounded MLOAD/MSTORE, no host editor syscall.
"""
from pathlib import Path
import argparse
from atlas_app import TEXT,GUI,BOTH,encode,decode

def editor_image(flags=BOTH):
    if flags not in (TEXT,GUI,BOTH):raise ValueError("profile")
    ops=[];labels={};fix=[]
    def emit(op,arg=0):ops.append((op,arg))
    def mark(n):assert n not in labels;labels[n]=len(ops)
    def branch(op,target):fix.append((len(ops),target));emit(op,0)
    def j(target):branch(13,target)
    def jz(target):branch(14,target)
    def push(x):emit(1,x)
    def load(x):emit(15,x)
    def store(x):emit(16,x)
    def sys(x):emit(18,x)
    def litstore(a,v):push(a);push(v);emit(20)
    # locals 0=len, 1=caret, 2=key, 3=mode, 4=index, 5=event.
    # 6=vertical-run, 7=preferred logical column, 8=direction, 9=line-start, 10=end/target.
    if flags&TEXT:mark("text");push(TEXT);store(3);j("common")
    if flags&GUI:mark("gui");push(GUI);store(3);j("common")
    mark("common");sys(32);store(5);load(5);jz("start")
    load(5);push(1);emit(11);jz("maybe_action")
    sys(33);store(2);j("key")
    mark("maybe_action");load(5);push(2);emit(11);jz("render")
    push(0);store(6);sys(33);push(1);emit(11);jz("action_end");j("home")
    mark("action_end");j("end")
    mark("start")
    strings=["AtlasEdit 0.1","Arrows  Home/End  Del  Backspace  Enter","Unsaved document - reference","Home","End"]
    offsets=[];base=1024
    for s in strings:
        offsets.append((base,len(s)))
        for ch in s:litstore(base,ord(ch));base+=1
    push(0);store(0);push(0);store(1);j("render")
    mark("key")
    load(2);push(261);emit(11);jz("not_up");push(0);store(8);j("vertical")
    mark("not_up");load(2);push(262);emit(11);jz("not_down");push(1);store(8);j("vertical")
    mark("not_down");push(0);store(6)
    for value,target in ((8,"backspace"),(256,"left"),(257,"right"),(258,"home"),(259,"end"),(260,"delete")):
        load(2);push(value);emit(11);jz("not_"+target);j(target);mark("not_"+target)
    # Insert printable ASCII or newline only, rejected key no change.
    load(2);push(10);emit(11);jz("printable");j("insert")
    mark("printable");load(2);push(32);emit(12);jz("upper");j("render")
    mark("upper");push(126);load(2);emit(12);jz("insert");j("render")
    mark("insert");load(0);push(1024);emit(12);jz("render")
    load(0);store(4)
    mark("shift_right");load(1);load(4);emit(12);jz("put")
    load(4);load(4);push(1);emit(6);emit(19);emit(20)
    load(4);push(1);emit(6);store(4);j("shift_right")
    mark("put");load(1);load(2);emit(20)
    load(0);push(1);emit(5);store(0);load(1);push(1);emit(5);store(1);j("render")
    mark("backspace");load(1);jz("render");load(1);push(1);emit(6);store(1);j("delete")
    mark("delete");load(1);load(0);emit(12);jz("render")
    load(1);store(4)
    mark("shift_left");load(4);push(1);emit(5);load(0);emit(12);jz("shrink")
    load(4);load(4);push(1);emit(5);emit(19);emit(20)
    load(4);push(1);emit(5);store(4);j("shift_left")
    mark("shrink");load(0);push(1);emit(6);store(0);j("render")
    mark("left");load(1);jz("render");load(1);push(1);emit(6);store(1);j("render")
    mark("right");load(1);load(0);emit(12);jz("render");load(1);push(1);emit(5);store(1);j("render")
    mark("home");push(0);store(1);j("render")
    mark("end");load(0);store(1);j("render")
    # Up/down operates on logical lines, not frontend-specific wrapping.
    # Preserve preferred column through runs of vertical movement,
    # including a TEXT<->GUI switch and clipping against shorter lines.
    mark("vertical");load(1);store(9)
    mark("line_start_loop");load(9);jz("line_start_done")
    load(9);push(1);emit(6);emit(19);push(10);emit(11);jz("line_start_prev");j("line_start_done")
    mark("line_start_prev");load(9);push(1);emit(6);store(9);j("line_start_loop")
    mark("line_start_done");load(6);jz("remember_col");j("vertical_direction")
    mark("remember_col");load(1);load(9);emit(6);store(7);push(1);store(6)
    mark("vertical_direction");load(8);jz("up");j("down")
    mark("up");load(9);jz("render")
    load(9);push(1);emit(6);store(10);load(10);store(4)
    mark("prev_start_loop");load(4);jz("prev_start_done")
    load(4);push(1);emit(6);emit(19);push(10);emit(11);jz("prev_step");j("prev_start_done")
    mark("prev_step");load(4);push(1);emit(6);store(4);j("prev_start_loop")
    mark("prev_start_done");load(4);load(7);emit(5);store(1)
    load(10);load(1);emit(12);jz("render");load(10);store(1);j("render")
    mark("down");load(1);store(4)
    mark("find_next");load(4);load(0);emit(12);jz("render")
    load(4);emit(19);push(10);emit(11);jz("next_step")
    load(4);push(1);emit(5);store(4);load(4);load(7);emit(5);store(10);j("next_col")
    mark("next_step");load(4);push(1);emit(5);store(4);j("find_next")
    mark("next_col");load(4);load(10);emit(12);jz("next_done")
    load(4);load(0);emit(12);jz("next_done")
    load(4);emit(19);push(10);emit(11);jz("next_col_step");j("next_done")
    mark("next_col_step");load(4);push(1);emit(5);store(4);j("next_col")
    mark("next_done");load(4);store(1);j("render")
    def label(x,y,i):
        for v in (x,y,*offsets[i]):push(v)
        sys(36)
    def view(x,y,w,h):
        for v in (x,y,w,h,0):push(v)
        load(0);load(1);sys(37)
    def button(x,y,w,h,act,i):
        for v in (x,y,w,h,act,*offsets[i]):push(v)
        sys(38)
    mark("render");sys(35)
    load(3);push(TEXT);emit(11);jz("gui_render")
    label(0,0,0);label(0,1,1);view(0,2,106,30);label(0,33,2);j("publish")
    mark("gui_render");label(12,8,0);button(12,26,80,30,1,3);button(100,26,80,30,2,4)
    label(192,35,1);view(12,62,830,382);label(12,455,2)
    mark("publish");sys(39);emit(21)
    for i,t in fix:ops[i]=(ops[i][0],labels[t])
    raw=encode(ops,flags,labels.get("text",65535),labels.get("gui",65535),2048,32767)
    decode(raw);return raw
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--profile",choices=["text","gui","both"],default="both");a=p.parse_args()
    a.output.write_bytes(editor_image({"text":TEXT,"gui":GUI,"both":BOTH}[a.profile]));print("AtlasEdit ATX3",a.output.stat().st_size,"bytes")

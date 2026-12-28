#!/usr/bin/env python3
"""ATX3 host reference contract and first real bytecode editor tests."""
import struct
from atlas_app import AppMachine, AppError, encode, decode, TEXT, GUI, BOTH
from atlas_edit_app import editor_image

def throws(fn,code):
    try:fn()
    except AppError as e:assert e.code==code,(e.code,code)
    else:raise AssertionError(code)

def main():
    raw=editor_image();p=decode(raw)
    assert p.flags==BOTH and p.text_entry!=p.gui_entry
    app=AppMachine(raw,TEXT)
    assert app.frame.mode==TEXT and app.frame.view.text=="" and app.frame.view.caret==0
    for ch in "Hello world\nAtlas16":app.key(ord(ch))
    assert app.frame.view.text=="Hello world\nAtlas16"
    after=app.frame.view
    app.switch(GUI);assert app.frame.mode==GUI and app.frame.view==after and len(app.frame.buttons)==2
    app.action(1);assert app.frame.view.caret==0
    app.key(260);app.key(ord("Y"));assert app.frame.view.text=="Yello world\nAtlas16"
    app.action(2);app.key(8);assert app.frame.view.text=="Yello world\nAtlas1"
    app.switch(TEXT);assert app.frame.view.text=="Yello world\nAtlas1" and app.frame.view.caret==len(app.frame.view.text)
    app.key(256);app.key(ord("!"));assert app.frame.view.text=="Yello world\nAtlas!1"
    app.key(258);app.key(8);app.key(256);assert app.frame.view.caret==0
    app.key(259);app.key(260);app.key(257);assert app.frame.view.caret==len(app.frame.view.text)
    before=app.frame;throws(lambda:app.action(1),"APP_EVENT");assert app.frame==before
    # Declared mode is a real contract; both existing frontends can be
    # built independently without changing the shared editor logic.
    for mode,other in ((TEXT,GUI),(GUI,TEXT)):
        one=AppMachine(editor_image(mode),mode);one.key(ord("a"))
        old=one.frame;throws(lambda:one.switch(other),"APP_MODE")
        assert one.frame==old and old.view.text=="a"
        throws(lambda:AppMachine(editor_image(mode),other),"APP_MODE")
    # Vertical movement follows logical newline-separated lines and
    # retains preferred column through shorter lines and a mode switch.
    nav=AppMachine(raw,TEXT)
    for ch in "012345\nab\nABCDEFG":nav.key(ord(ch))
    nav.key(256);nav.key(256);assert nav.frame.view.caret==15
    nav.key(261);assert nav.frame.view.caret==9 # shorter line clamp
    nav.switch(GUI);nav.key(261);assert nav.frame.view.caret==5
    nav.key(262);assert nav.frame.view.caret==9
    nav.key(262);assert nav.frame.view.caret==15
    nav.key(262);assert nav.frame.view.caret==15 # last line no-op
    nav.key(256);nav.key(261);nav.key(261);assert nav.frame.view.caret==4
    nav.key(258);nav.key(261);assert nav.frame.view.caret==0
    nav.key(262);assert nav.frame.view.caret==7
    # Full capacity is bounded; editing at start moves all words and
    # deleting restores a free slot, without spilling into labels.
    cap=AppMachine(raw,TEXT)
    for _ in range(1024):cap.key(ord("x"))
    cap.key(ord("z"));assert len(cap.frame.view.text)==1024
    cap.key(258);cap.key(260);cap.key(ord("z"))
    assert cap.frame.view.text=="z"+"x"*1023
    # Faults on a valid image cannot publish private memory or UI state.
    code=[(18,35),(18,39),(21,0),(1,0),(1,7),(20,0),(1,99),(19,0),(21,0)]
    bad=encode(code,BOTH,0,3,16,50)
    m=AppMachine(bad,TEXT);frame=m.frame;memory=m.memory
    throws(lambda:m.switch(GUI),"APP_MEMORY")
    assert m.frame==frame and m.memory==memory
    # Reject malformed images, including unreachable op/SYS and invalid entry.
    for image in (raw[:-1],raw+b"\x00",b"ATX2"+raw[4:],raw[:20]+b"\x01\x00"+raw[22:]):
        throws(lambda image=image:decode(image),"APP_FORMAT")
    for code_ in ([(21,0),(18,999)],[(21,0),(19,1)],[(21,0),(13,9)]):
        throws(lambda code_=code_:decode(encode(code_,TEXT,0,0xffff,16,50)),"APP_FORMAT")
    # No automatic fallback for app mode mismatch, no forged action.
    m=AppMachine(raw,GUI);throws(lambda:m.action(99),"APP_EVENT")
    # A yield without a sealed frame is invalid.
    throws(lambda:AppMachine(encode([(21,0)],TEXT,0,0xffff,16,10),TEXT),"APP_UI")
    throws(lambda:AppMachine(encode([(13,0)],TEXT,0,0xffff,16,10),TEXT),"APP_BUDGET")
    print("PASS ATX3 dual-mode editor, 1024-char capacity, transactional rollback, mode manifests and input/widget contract")
if __name__=="__main__":main()

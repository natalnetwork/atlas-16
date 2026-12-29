"""Shared native ATX3 writer core, exact fixed-width document viewport."""
from atlas_edit_app import editor_image
from atlas_app import AppMachine,TEXT,GUI,BOTH,decode

def main():
    raw=editor_image(writer=True,seeded=True)
    app=decode(raw,editor_services=True,editor_open=True)
    assert app.flags==BOTH
    assert len(raw)<=4096 and any(op==18 and arg==41 for op,arg in app.code)
    assert not any(op==18 and arg==40 for op,arg in app.code)
    # Both frontends must edit the very same document, not transform it.
    m=AppMachine(raw,TEXT,editor_services=True,editor_open=True,seed="Dear Reader,\n")
    assert m.frame.labels[0].text=="AtlasWriter 0.1"
    assert m.frame.view.text=="Dear Reader,\n" and m.frame.view.caret==0
    assert m.frame.viewport==(25,3,56,29)
    m.key(259)
    for c in "A letter.":m.key(ord(c))
    m.key(10);m.key(ord("X"))
    assert m.frame.view.text=="Dear Reader,\nA letter.\nX"
    text,caret=m.frame.view.text,m.frame.view.caret
    m.switch(GUI)
    assert m.frame.viewport==(31,62,792,382)
    assert m.frame.view.text==text and m.frame.view.caret==caret
    m.action(1);assert m.frame.view.caret==0
    m.action(2);assert m.frame.view.caret==len(text)
    m.key(8);m.key(ord("Y"));m.switch(TEXT)
    assert m.frame.view.text=="Dear Reader,\nA letter.\nY"
    assert m.frame.view.caret==len(m.frame.view.text)
    # 1024-character buffer limit and no language autoindent.
    n=AppMachine(raw,GUI,editor_services=True,editor_open=True,seed="X"*1023)
    n.key(259);n.key(ord("Z"));n.key(ord("Q"))
    assert n.frame.view.text=="X"*1023+"Z"
    assert n.frame.view.caret==1024
    m=AppMachine(raw,TEXT,editor_services=True,editor_open=True)
    for c in "FOR A=1 TO 3":m.key(ord(c))
    m.key(10)
    assert m.frame.view.text=="FOR A=1 TO 3\n"
    print("PASS Writer actual ATX3 shared core, seed, fixed 56 columns, TEXT/GUI navigation, plain newline, capacity")
if __name__=="__main__":main()

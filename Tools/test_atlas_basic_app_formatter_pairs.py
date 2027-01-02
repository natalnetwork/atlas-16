"""Run same native Sheet and DB events with baseline/compact formatter."""
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE,AppError
from test_atx3_native_event import Native,assembled,ROOT,STATUS
from atlas_basic_app import compile_app
def run():
    r,l=assembled()
    for name,sequence in [('SHEET.BAS','E12\nNE7\nN=A+B\n'),('DB.BAS','E-12\nNE34\nTR1\nE7\n')]:
        s=(ROOT/'Software/sdk'/name).read_text()
        raw=[compile_app(s,compact_bounds=True,compact_formatter=c,fast_formatter=f) for c,f in ((False,False),(True,False),(False,True))]
        a=[AppMachine(x,TEXT) for x in raw];n=[Native(r,l,x) for x in raw]
        for i in range(3):n[i].event(START,TEXT,0,1,a[i])
        def agree():
            for x in a[1:]:
                assert a[0].frame==x.frame and a[0].memory==x.memory
                assert a[0]._locals[:52]==x._locals[:52]
        agree()
        for k in map(ord,sequence):
            for i in range(3):a[i].key(k);n[i].event(KEY,TEXT,k,1,a[i])
            agree()
        for i in range(3):a[i].switch(GUI);n[i].event(MODE,GUI,0,1,a[i])
        agree()
        print('PASS actual native paired',name,'image bytes',[len(x) for x in raw],
              'event instructions',[x.cycles for x in n])
    source='''APP TEXT
DIM B$(2)
ON START
 B$="ok"
ENDON
ON KEY
 B$=STR$(-32768)
ENDON
DRAW TEXT
 LABEL 0,0,B$
ENDDRAW
'''
    for compact,fast in ((False,False),(True,False),(False,True)):
        raw=compile_app(source,compact_formatter=compact,fast_formatter=fast);a=AppMachine(raw,TEXT);n=Native(r,l,raw)
        n.event(START,TEXT,0,1,a)
        before=(a.memory,a._locals,a.frame)
        try:a.key(ord('X'))
        except AppError as e:assert STATUS[e.code]==6
        else:raise AssertionError('oversized STR$ accepted')
        n.event(KEY,TEXT,ord('X'),6)
        assert (a.memory,a._locals,a.frame)==before
    print('PASS all three decimal formatters rollback on insufficient destination capacity')
if __name__=='__main__':run()

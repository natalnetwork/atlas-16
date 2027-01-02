"""Actual native database state and independent host exchange checks."""
import random
from atlas_app import AppMachine,TEXT,START,KEY
from atlas_basic_app import compile_app
from atlas_db_exchange import Database,Child,DBError,snapshot,encode_db,decode_db,export_csv,import_csv,join
from test_atx3_native_event import Native,assembled,ROOT
def fail(f):
    try:f()
    except DBError:return
    raise AssertionError('invalid DB accepted')
def run():
    raw=compile_app((ROOT/'Software/sdk/DB.BAS').read_text(),compact_bounds=True)
    r,l=assembled();a=AppMachine(raw,TEXT);n=Native(r,l,raw);n.event(START,TEXT,0,1,a)
    for ch in 'E-12\nNE34\nTR1\nE7\nNR2\nE8\n':
        k=ord(ch);a.key(k);n.event(KEY,TEXT,k,1,a)
    b=(8192,10304)[n.m.ram[166]];s=tuple(n.m.ram[b:b+143])
    assert s==a._locals+a.memory
    db=snapshot(raw,s)
    assert db==Database((-12,34,None),(Child(1,7),Child(2,8),None))
    assert join(db)==((1,7,1,-12),(2,8,2,34))
    assert join(db,parent=2)==((2,8,2,34),)
    assert join(db,minimum=8)==((2,8,2,34),)
    assert join(db,parent=3)==()
    binary=encode_db(db);assert decode_db(binary)==db
    p,c=export_csv(db)
    assert p==b'id,value\r\n1,-12\r\n2,34\r\n'
    assert c==b'id,parent_id,value\r\n1,1,7\r\n2,2,8\r\n'
    assert import_csv(p,c)==db
    assert import_csv(b'\xef\xbb\xbfid,value\n2,34\n1,-12\n',c)==db
    for i in range(len(binary)):fail(lambda:decode_db(binary[:i]))
    fail(lambda:decode_db(binary+b'\0'))
    def alter(i,v):
        z=list(s);z[i]=v;return tuple(z)
    for i,v in ((64+6,2000),(64+9,1000),(64+12,3),(64+14,0xFFFF),(64+11,1),(64+15,0)):
        fail(lambda:snapshot(raw,alter(i,v)))
    fail(lambda:snapshot(raw[:-1],s))
    fail(lambda:snapshot(raw,s[:-1]))
    for cp,cc in [(p+b'1,7\r\n',c),(p,c+b'3,3,9\r\n'),(p,c+b'3,1,1000\n'),
        (p,c+b'3,1,=1+1\n'),(p,c+b'3,1,7,8\n'),(p,c+b'0,1,7\n'),
        (p,c.replace(b'1,1,7',b'1,4,7')),(b'id,value\n1,01\n',c),
        (b'id,value\n1,0\x00\n',c),(p,b' '*513)]:
        fail(lambda:import_csv(cp,cc))
    fail(lambda:join(db,parent=True))
    empty=Database((None,0,None),(None,Child(2,0),None))
    assert import_csv(*export_csv(empty))==decode_db(encode_db(empty))==empty
    rng=random.Random(1603)
    for _ in range(1000):
        parents=tuple(rng.choice((None,rng.randint(-999,999))) for i in range(3))
        active=[i for i in range(1,4) if parents[i-1] is not None]
        children=tuple(None if not active or rng.randrange(2) else Child(rng.choice(active),rng.randint(-999,999)) for i in range(3))
        model=Database(parents,children)
        assert decode_db(encode_db(model))==import_csv(*export_csv(model))==model
        filt=rng.randint(1,3);lo=rng.randint(-999,999)
        expect=[]
        for i,ch in enumerate(children,1):
            if ch is not None and ch.parent==filt and ch.value>=lo:
                expect.append((i,ch.value,ch.parent,parents[ch.parent-1]))
        assert join(model,parent=filt,minimum=lo)==tuple(expect)
    print('PASS actual native database snapshot, 1000 models CSV/binary roundtrip, restricted FK and filtered join')
    return db
if __name__=='__main__':run()

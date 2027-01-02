"""Offline worksheet snapshot and ODS exchange, test actual guest state."""
import io, random, zipfile, xml.etree.ElementTree as ET
from atlas_app import AppMachine,TEXT,START,KEY
from test_atx3_native_event import Native,assembled,ROOT
from atlas_basic_app import compile_app
from atlas_sheet_exchange import snapshot, encode_sheet, decode_sheet, export_ods, SheetError, Cell, Sheet

def refuse(fn):
    try:fn()
    except SheetError:return
    raise AssertionError('invalid worksheet accepted')

def run():
    raw=compile_app((ROOT/'Software/sdk/SHEET.BAS').read_text(),compact_bounds=True)
    a=AppMachine(raw,TEXT)
    r,l=assembled();n=Native(r,l,raw);n.event(START,TEXT,0,1,a)
    def state():
        b=(8192,10304)[n.m.ram[166]]
        s=tuple(n.m.ram[b:b+130]);assert s==a._locals+a.memory
        return s
    def keys(seq):
        for ch in seq:
            k=ord(ch);a.key(k);n.event(KEY,TEXT,k,1,a)
    keys('E12\nNE7\nN=A+B\nN=C-B\n')
    s=state();m=snapshot(raw,s)
    assert m.values==(12,7,19,12,0,0,0,0,0)
    assert m.cells[2].kind==1 and (m.cells[2].left,m.cells[2].right)==(0,1)
    assert m.cells[3].kind==2 and (m.cells[3].left,m.cells[3].right)==(2,1)
    encoded=encode_sheet(m);assert decode_sheet(encoded)==m
    ods=export_ods(m);assert ods==export_ods(m)
    ns={'o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
    with zipfile.ZipFile(io.BytesIO(ods)) as z:
        assert z.namelist()==['mimetype','content.xml','META-INF/manifest.xml']
        assert z.infolist()[0].compress_type==zipfile.ZIP_STORED and not z.infolist()[0].extra
        assert z.read('mimetype')==b'application/vnd.oasis.opendocument.spreadsheet'
        root=ET.fromstring(z.read('content.xml'))
        cells=root.findall('.//t:table-cell',ns);assert len(cells)==9
        q=lambda k:'{'+ns[k[0]]+'}'+k[2:]
        assert [int(c.attrib[q('o:value')]) for c in cells]==list(m.values)
        assert cells[2].attrib[q('t:formula')]=='of:=[.A1]+[.B1]'
        assert cells[3].attrib[q('t:formula')]=='of:=[.C1]-[.B1]'
        manifest=ET.fromstring(z.read('META-INF/manifest.xml'))
        mf='{urn:oasis:names:tc:opendocument:xmlns:manifest:1.0}'
        assert [(e.get(mf+'full-path'),e.get(mf+'media-type')) for e in manifest]==[
            ('/','application/vnd.oasis.opendocument.spreadsheet'),('content.xml','text/xml')]
        assert b'xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2"' in z.read('content.xml')
        assert all(c.find('x:p',ns).text==str(v) for c,v in zip(cells,m.values))
    def change(i,v):
        z=list(s);z[i]=v;return tuple(z)
    for i,v in [(64+8,20),(64+17,1),(64+26,9),(64+42,0),(64+6,1000),(64+15,3)]:
        refuse(lambda:snapshot(raw,change(i,v)))
    refuse(lambda:snapshot(raw[:-1]+bytes([raw[-1]^1]),s))
    refuse(lambda:snapshot(raw,s[:-1]))
    refuse(lambda:snapshot(raw,change(0,True)))
    refuse(lambda:decode_sheet(encoded+b'\0'))
    for i in range(len(encoded)):
        refuse(lambda:decode_sheet(encoded[:i]))
    keys('PPP=D+B\n')
    cycle=snapshot(raw,state())
    assert cycle.values[:4]==(None,7,None,None)
    stale=list(state());stale[64+6]=65535
    assert snapshot(raw,tuple(stale))==cycle
    false_resolved=list(state());false_resolved[64+15]=65535
    refuse(lambda:snapshot(raw,tuple(false_resolved)))
    assert decode_sheet(encode_sheet(cycle))==cycle
    refuse(lambda:export_ods(cycle))
    keys('E-3\n')
    recovered=snapshot(raw,state())
    assert recovered.values[:4]==(-3,7,4,-3)
    assert decode_sheet(encode_sheet(recovered))==recovered
    assert export_ods(recovered)
    for i in range(9):
        # Reserved byte must never permit a second binary representation.
        b=bytearray(encoded);b[8+6*i+1]=1
        refuse(lambda:decode_sheet(bytes(b)))
    last=Sheet((Cell(1,0,4,8),)+tuple(Cell(literal=i) for i in range(1,9)))
    with zipfile.ZipFile(io.BytesIO(export_ods(last))) as z:
        root=ET.fromstring(z.read('content.xml'))
        assert root.findall('.//t:table-cell',ns)[0].attrib[q('t:formula')]=='of:=[.B2]+[.C3]'
    rng=random.Random(1601)
    for _ in range(3000):
        cells=tuple(Cell(literal=rng.randint(-999,999)) if rng.randrange(3)==0
            else Cell(rng.randint(1,2),0,rng.randrange(9),rng.randrange(9)) for i in range(9))
        model=Sheet(cells)
        # Independent fixed-point oracle, like the guest's dependency passes.
        v=[c.literal if c.kind==0 else None for c in cells]
        for j in range(9):
            for i,c in enumerate(cells):
                if c.kind and v[i] is None and v[c.left] is not None and v[c.right] is not None:
                    x=v[c.left]+v[c.right] if c.kind==1 else v[c.left]-v[c.right]
                    if -9999<=x<=9999:v[i]=x
        assert model.values==tuple(v)
        assert decode_sheet(encode_sheet(model))==model
        if None in v:refuse(lambda:export_ods(model))
        else:assert export_ods(model)
    print('PASS actual native Sheet snapshots; 3000 independent model comparisons, canonical model, ODF XML, cycle/refusal/recovery')
if __name__=='__main__':run()

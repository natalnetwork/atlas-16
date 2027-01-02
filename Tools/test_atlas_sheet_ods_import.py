"""Strict offline import of the supported small ODF spreadsheet subset."""
import io,random,struct,zipfile
from atlas_sheet_exchange import Cell,Sheet,export_ods,import_ods,SheetError
MODEL=Sheet((Cell(literal=-3),Cell(literal=7),Cell(1,0,0,1),
             Cell(2,0,2,1),Cell(),Cell(),Cell(),Cell(),Cell()))
def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {i.filename:z.read(i) for i in z.infolist()}
def pack(p,*,compression=zipfile.ZIP_DEFLATED):
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for name,data in p.items():
            z.writestr(name,data,compress_type=zipfile.ZIP_STORED if name=='mimetype' else compression)
    return o.getvalue()
def fail(raw):
    try:import_ods(raw)
    except SheetError:return
    raise AssertionError('invalid ODS accepted')
def run():
    raw=export_ods(MODEL);p=parts(raw);assert import_ods(raw)==MODEL
    assert import_ods(pack(p))==MODEL
    x=dict(p);x['content.xml']=x['content.xml'].replace(b'xmlns:of=',b'xmlns:formula=').replace(b'"of:=',b'"formula:=')
    assert import_ods(pack(x))==MODEL
    x['content.xml']=x['content.xml'].replace(b'><',b'>\n<')
    assert import_ods(pack(x))==MODEL
    for old,new in [
        (b'of:=[.A1]+[.B1]',b'of:=[.A1]+[.Z9]'),
        (b'of:=[.A1]+[.B1]',b'of:=[.A1]+[.C1]'),
        (b'of:=[.A1]+[.B1]',b'of:=[.A1]*[.B1]'),
        (b'of:=[.A1]+[.B1]',b'of:=[.A1]+[Other.B1]'),
        (b'office:value="4"',b'office:value="5"'),
        (b'>4</text:p>',b'>5</text:p>'),
        (b'office:value="-3"',b'office:value="-1000"'),
        (b'office:value="7"',b'office:value="7.0"'),
        (b'<table:table-row>',b'<table:table-row table:number-rows-repeated="99">'),
        (b'<text:p>7</text:p>',b'<text:p><text:span>7</text:span></text:p>'),
        (b'xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2"',b'xmlns:of="urn:untrusted"'),
        (b'<table:table-row>',b'<table:table-row><table:covered-table-cell/>')
    ]:
        assert old in p['content.xml']
        x=dict(p);x['content.xml']=x['content.xml'].replace(old,new,1);fail(pack(x))
    x=dict(p);x['content.xml']=x['content.xml'].replace(
        b' xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2"',b'',1).replace(
        b'<table:table-column ',b'<table:table-column xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2" ',1)
    fail(pack(x))
    for bad in [b'junk',raw[:-20],raw+b'junk',pack(p|{'../surprise':b'x'}),pack(p|{'mimetype':b'bad'}),
                pack(p|{'content.xml':b'<!DOCTYPE x [<!ENTITY x "x">]><x>&x;</x>'}),
                pack(p|{'META-INF/manifest.xml':b'<bad/>'}),
                pack(p|{'content.xml':b' '*65537})]:
        fail(bad)
    # Duplicate names, prepended/trailing data, corrupt compressed payload and
    # central-directory end counts are all refused as SheetError.
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',UserWarning)
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for name,data in p.items():z.writestr(name,data)
            z.writestr('content.xml',p['content.xml'])
        fail(out.getvalue())
    compressed=pack(p);mut=bytearray(compressed)
    with zipfile.ZipFile(io.BytesIO(compressed)) as z:
        i=z.getinfo('content.xml')
        off=i.header_offset+30+len(i.filename.encode())+len(i.extra)
        mut[off:off+i.compress_size]=b'\xff'*i.compress_size
    fail(bytes(mut))
    mut=bytearray(raw);struct.pack_into('<H',mut,len(mut)-12,4);fail(bytes(mut))
    rng=random.Random(1602);count=0
    for _ in range(200):
        cells=[]
        for i in range(9):
            if i==0 or rng.randrange(2):cells.append(Cell(literal=rng.randint(-100,100)))
            else:cells.append(Cell(rng.randint(1,2),0,rng.randrange(i),rng.randrange(i)))
        model=Sheet(tuple(cells))
        assert import_ods(export_ods(model))==model
        count+=1
    print('PASS bounded ODS supported subset import, 200 seeded roundtrips and malformed/unsupported refusal')
if __name__=='__main__':run()

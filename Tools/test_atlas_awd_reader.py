"""Portable C structural reader against independent Python AWD1 oracle."""
import argparse,ctypes as C,os,random,struct,subprocess,tempfile,json,hashlib,io,zlib
from pathlib import Path
from atlas_writer_odf import Style,Text,Picture,Paragraph,Document,encode_awd,canonical,FONTS,ALIGN,MIMES
from test_atlas_writer_odf import document,image
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
P=C.c_void_p
class Info(C.Structure):
    _fields_=[("margins",C.c_uint16*4),("paragraphs",C.c_uint16),("items",C.c_uint16),("images",C.c_uint16),("reserved",C.c_uint16),
              ("text_bytes",C.c_uint32),("image_bytes",C.c_uint32)]
class Event(C.Structure):
    _fields_=[("kind",C.c_uint8),("alignment",C.c_uint8),("tab_count",C.c_uint8),("font",C.c_uint8),
              ("half_points",C.c_uint8),("flags",C.c_uint8),("mime",C.c_uint8),("reserved",C.c_uint8),
              ("paragraph_index",C.c_uint16),("item_index",C.c_uint16),("item_count",C.c_uint16),
              ("width",C.c_uint16),("height",C.c_uint16),("pixel_width",C.c_uint16),("pixel_height",C.c_uint16),("desc_length",C.c_uint16),
              ("tabs_offset",C.c_uint32),("payload_offset",C.c_uint32),("payload_length",C.c_uint32),("desc_offset",C.c_uint32)]
VISIT=C.CFUNCTYPE(C.c_int,P,C.POINTER(Event))
def library(out,source):
    subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic","-fPIC","-shared",str(source),"-I"+str(ROOT/"Software/tools"),"-o",str(out)],check=True)
    l=C.CDLL(str(out))
    l.atlas_awd_validate.argtypes=[P,C.c_size_t,C.POINTER(Info),C.POINTER(C.c_size_t)]
    l.atlas_awd_validate.restype=C.c_int
    l.atlas_awd_walk.argtypes=[P,C.c_size_t,VISIT,P,C.POINTER(Info),C.POINTER(C.c_size_t)]
    l.atlas_awd_walk.restype=C.c_int
    return l
def run(l,raw,expected=None,stop=False):
    data=C.create_string_buffer(raw,len(raw));info=Info();err=C.c_size_t(999);events=[]
    @VISIT
    def receive(_,ev):
        events.append(Event.from_buffer_copy(ev.contents))
        return 1 if stop else 0
    rc=l.atlas_awd_walk(data,len(raw),receive,None,C.byref(info),C.byref(err))
    assert data.raw==raw
    if expected is None:
        assert rc and not events and not any(bytes(info)),(rc,len(events),bytes(info).hex())
        return rc
    assert rc==(8 if stop else 0),(rc,err.value)
    if stop:assert len(events)==1;return rc
    d=canonical(expected);assert tuple(info.margins)==d.margins
    assert (info.paragraphs,info.items,info.images)==(len(d.paragraphs),sum(len(p.items) for p in d.paragraphs),sum(isinstance(i,Picture) for p in d.paragraphs for i in p.items))
    assert info.text_bytes==sum(len(i.text.encode()) for p in d.paragraphs for i in p.items if isinstance(i,Text))
    assert info.image_bytes==sum(len(i.data) for p in d.paragraphs for i in p.items if isinstance(i,Picture))
    seq=iter(events);pos=16
    for pi,p in enumerate(d.paragraphs):
        v=next(seq);assert (v.kind,v.paragraph_index,v.item_index,v.alignment,v.tab_count,v.item_count)==(0,pi,65535,ALIGN.index(p.alignment),len(p.tabs),len(p.items))
        assert v.tabs_offset==pos+4 and tuple(struct.unpack_from("<"+"H"*v.tab_count,raw,v.tabs_offset))==p.tabs
        pos+=4+2*len(p.tabs)
        for ii,i in enumerate(p.items):
            v=next(seq);assert (v.paragraph_index,v.item_index)==(pi,ii)
            if isinstance(i,Text):
                s=i.style;b=i.text.encode();assert (v.kind,v.font,v.half_points,v.flags,v.payload_length,v.payload_offset)==(1,FONTS.index(s.font),s.half_points,int(s.bold)|int(s.italic)<<1|int(s.underline)<<2,len(b),pos+6)
                assert raw[v.payload_offset:v.payload_offset+len(b)]==b;pos+=6+len(b)
            else:
                desc=i.description.encode();assert (v.kind,v.mime,v.width,v.height,v.desc_length,v.payload_length)==(2,MIMES.index(i.mime),i.width,i.height,len(desc),len(i.data))
                assert v.pixel_width==24 and v.pixel_height==16
                assert v.desc_offset==pos+12 and v.payload_offset==pos+12+len(desc)
                assert raw[v.desc_offset:v.desc_offset+len(desc)]==desc and raw[v.payload_offset:v.payload_offset+len(i.data)]==i.data
                pos+=12+len(desc)+len(i.data)
    assert next(seq,None) is None and pos==len(raw)
    return 0
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_awd_reader.c");p.add_argument("--report",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        l=library(Path(td)/"r.so",a.source)
        d=document();raw=encode_awd(d);assert run(l,raw,d)==0
        assert run(l,raw,d,stop=True)==8
        rng=random.Random(1616)
        for i in range(120):
            paragraphs=[];margins=tuple(rng.randrange(500,5001) for _ in range(4))
            for _ in range(rng.randrange(1,7)):
                items=[]
                for _ in range(rng.randrange(5)):
                    s=Style(rng.choice(FONTS),rng.randrange(12,145),*(bool(rng.randrange(2)) for _ in range(3)))
                    text="".join(rng.choice("ABC012 äöüéãç•\t\n ") for _ in range(rng.randrange(1,90)))
                    items.append(Text(s,text))
                tabs=tuple(sorted(rng.sample(range(1,21000-margins[0]-margins[1]),rng.randrange(5))))
                paragraphs.append(Paragraph(rng.choice(ALIGN),tabs,tuple(items)))
            v=canonical(Document(margins,tuple(paragraphs)));run(l,encode_awd(v),v)
        # Real progressive JPEG and indexed PNG use the same event contract.
        for fmt in ("progressive","indexed"):
            b=io.BytesIO()
            if fmt=="progressive":
                with Image.open(io.BytesIO(image("JPEG"))) as im:im.save(b,"JPEG",progressive=True)
                mime="image/jpeg"
            else:
                im=Image.new("P",(24,16),1);im.putpalette([0,0,0,255,255,255]+[0]*762);im.save(b,"PNG");mime="image/png"
            v=Document(paragraphs=(Paragraph(items=(Picture(mime,b.getvalue(),1000,800),)),))
            run(l,encode_awd(v),v)
        def byte(off,v):return raw[:off]+bytes([v])+raw[off+1:]
        def word(off,v):return raw[:off]+struct.pack("<H",v)+raw[off+2:]
        # Locate independent expected offsets from first model.
        pos=24
        text1=d.paragraphs[0].items[0].text.encode();pos2=pos+6+len(text1)
        text2=d.paragraphs[0].items[1].text.encode();pic=pos2+6+len(text2)
        jpeg=pic+12+len(d.paragraphs[0].items[2].description.encode())
        png=raw.index(b"\x89PNG\r\n\x1a\n")
        pdim=bytearray(raw);struct.pack_into(">I",pdim,png+16,2049)
        struct.pack_into(">I",pdim,png+29,zlib.crc32(pdim[png+12:png+29]))
        # APNG chunk with good CRC and adjusted exact AWD image length.
        apng_payload=struct.pack(">II",1,0);chunk=b"acTL"+apng_payload
        apng=bytearray(raw);insert=struct.pack(">I",len(apng_payload))+chunk+struct.pack(">I",zlib.crc32(chunk))
        apng[png+33:png+33]=insert
        pngrec=png-12-len(d.paragraphs[2].items[0].description.encode())
        struct.pack_into("<I",apng,pngrec+8,len(d.paragraphs[2].items[0].data)+len(insert))
        broken=[("bad-magic",byte(0,0)),("version",word(4,2)),("margin",word(6,1)),("paragraphs",word(14,0)),
          ("alignment",byte(16,4)),("tab-order",word(22,2500)),("font",byte(pos+1,3)),("size",byte(pos+2,1)),
          ("flags",byte(pos+3,8)),("utf8",byte(pos+6,0xc0)),("control",byte(pos+6,1)),("image-size",word(pic+2,65535)),
          ("jpeg-start",byte(jpeg,0)),("jpeg-end",byte(jpeg+len(d.paragraphs[0].items[2].data)-1,0)),("png-crc",byte(png+29,raw[png+29]^1)),("png-dimensions",bytes(pdim)),("png-animation",bytes(apng)),("trailing",raw+b"x"),
          ("truncated",raw[:-1]),("duplicate-style",raw[:pos2+1]+raw[pos+1:pos+4]+raw[pos2+4:])]
        for name,value in broken:run(l,value)
        # Exact prefix truncation for every byte in the illustrated doc.
        for n in range(len(raw)):run(l,raw[:n])
        print(f"PASS C AWD1 123 exact model/event comparisons, {len(broken)} defects and {len(raw)} truncations, callback abort; no partial visitor on invalid")
        if a.report:a.report.write_text(json.dumps({"models":123,"explicit_defects":[n for n,_ in broken],"truncations":len(raw),"structural_encoded_raster_only":True},indent=2)+"\n")
if __name__=="__main__":main()

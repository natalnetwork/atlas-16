"""Measure reference host cost of full vs metadata-only second scan.
No guest/FPGA/physical Cortex-A9 cycle claim.
"""
import argparse,ctypes as C,io,json,random,statistics,tempfile,time
from pathlib import Path
from PIL import Image
from atlas_writer_odf import Document,Paragraph,picture_from_bytes,encode_awd
from test_atlas_awd_reader import library,Info,Event,VISIT
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path);a=p.parse_args()
    rng=random.Random(1616);im=Image.frombytes("RGB",(640,480),rng.randbytes(640*480*3));out=io.BytesIO();im.save(out,"PNG")
    pic=picture_from_bytes(out.getvalue(),10000,7500);raw=encode_awd(Document(paragraphs=(Paragraph(items=(pic,)),)))
    source=ROOT/"Software/tools/atlas_awd_reader.c"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/"full.c";s=source.read_text();assert s.count("visit==NULL")==2;base.write_text(s.replace("visit==NULL","true"))
        libs=[library(d/"base.so",base),library(d/"new.so",source)]
        data=C.create_string_buffer(raw,len(raw));i=Info();err=C.c_size_t()
        calls=[]
        @VISIT
        def visitor(_,e):calls.append(bytes(e.contents));return 0
        def check(l):
            calls.clear();assert l.atlas_awd_walk(data,len(raw),visitor,None,C.byref(i),C.byref(err))==0
            return list(calls),bytes(i)
        assert check(libs[0])==check(libs[1])
        times=[[],[]]
        # Alternate order to reduce drift, report only observed host wall time.
        for k in range(14):
            for j in (0,1) if k%2==0 else (1,0):
                start=time.perf_counter_ns();check(libs[j]);times[j].append(time.perf_counter_ns()-start)
        # Exact deterministic CRC input count: each PNG chunk type/data,
        # baseline checks both full passes; optimized second only IHDR.
        pos=8;crc_bytes=0
        while pos<len(pic.data):
            n=int.from_bytes(pic.data[pos:pos+4],"big");crc_bytes+=4+n;pos+=n+12
        assert pos==len(pic.data)
        base_ns,new_ns=(int(statistics.median(x)) for x in times)
        report={"scope":"host x86 wall time, not native guest or physical HPS cycles","image_bytes":len(pic.data),
            "baseline_crc_bytes":2*crc_bytes,"optimized_crc_bytes":crc_bytes+17,
            "baseline_median_ns":base_ns,"optimized_median_ns":new_ns,"exact_events":True}
        print(json.dumps(report,indent=2))
        if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()

"""Full offline SDK32/0.39 workflow against private DOS1d1/DOS1d2/DOS1d3b linked ROM.

No supplied lease, no staged metadata bank writes. Fixture ZIP exists
only in a temporary directory, is not a new SDK and is never published.
"""
import argparse,json,struct,sys,tempfile,zipfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/tools")]
from package_atlas_dir_glob import NAME,PREFIX,SDK_SHA,FONT_SHA,ROM_SHA,profile_source,sha
from build_atlas_os_overlay_candidate import partition
from atlas_dos_snapshot_integration import build
from test_dir_glob_browser import run

def once(h,a,b):
    if h.count(a)!=1:raise ValueError("fixture source drift: "+a[:80])
    return h.replace(a,b,1)
def model_core():
    new=(ROOT/"Software/simulator/instruction_overlay_core.js").read_text()
    old=once(new,'''function bankedDesktop(physical,selector,scratch,gates,returnSites=[]){
 if(!Array.isArray(returnSites)||returnSites.some(pc=>!Number.isInteger(pc)||pc<0||pc>=24576)||new Set(returnSites).size!==returnSites.length)
  throw Error("Invalid checked selector return sites");
 const returns=new Set(returnSites);''','function bankedDesktop(physical,selector,scratch,gates){')
    old=once(old,'(!inside(this.pc)&&!returns.has(this.pc))','!inside(this.pc)')
    return old,new
def make(sdk,font,kit,reader=False,file_reader=False):
    assert sha(sdk.read_bytes())==SDK_SHA and sha(font.read_bytes())==FONT_SHA
    with zipfile.ZipFile(sdk) as z:
        html=z.read("Atlas-Native-App-SDK-0.32/Atlas16-Desktop-Runtime-0.38.html").decode()
    base,_,pl,_,pg=partition(profile_source(font,False),extended=True,monitor_page=True,basic_expr_common=True)
    assert sha(base)==ROM_SHA
    if file_reader:
        from atlas_dos_file_integration import build as file_build
        builder=file_build
        reader=True
    elif reader:
        from atlas_dos_snapshot_reader import build as reader_build
        builder=reader_build
    else:builder=build
    raw,m,l,report,gates=builder(profile_source(font,True));assert m['published_pages']==4
    def words(b):return list(struct.unpack(f"<{len(b)//2}H",b))
    def packed(w):return json.dumps(w,separators=(",",":"))
    prior=words(base);nw=words(raw);oldcore,newcore=model_core()
    html=once(html,oldcore,newcore)
    html=once(html,"const ROM="+packed(prior[:32768])+";","const ROM="+packed(nw[:32768])+";")
    old="bankedDesktop("+packed(prior)+",25760,9998,"+json.dumps(pg)+");"
    new="bankedDesktop("+packed(nw)+",25760,9998,"+json.dumps(gates)+","+json.dumps([l['DOS1D_RETURN_WRITE'][1]])+");"
    guard='''
globalThis.AtlasDesktopRuntime.AtlasDesktopCPU=class extends globalThis.AtlasDesktopRuntime.AtlasDesktopCPU{
 write(a,v){
   a&=32767;v&=65535;
   if((a>=3250&&a<=3254&&v!==0)||(a===3521&&v!==0)||
      (a===25648&&(v===218||v===16602)))throw Error("Unarmed DOS1d candidate touched private metadata bank or lease");
   super.write(a,v);
 }
};
'''
    if reader:
        guard=once(guard,'   super.write(a,v);',"""   if(v!==0&&((a>=3230&&a<3247)||a===3340||a===3341||a===3342||
      a===3390||a===3422||a===3454||a===3486))throw Error("Unarmed DOS1d2 reader touched private result or handle");
   super.write(a,v);""")
    if file_reader:
        guard=once(guard,'   super.write(a,v);',"""   if((v!==0&&a>=3530&&a<=3577)||(a===25648&&(v===219||v===16603)))
      throw Error("Unarmed DOS1d3b file touched private result, ticket or data bank");
   super.write(a,v);""")
    html=once(html,old,new+guard)
    def basic_profile(x):return json.dumps({"postChar":x["SHELL_POST_CHAR"][1],"basicEntry":x["SHELL_BASIC"]})
    html=once(html,"const BASIC_TEST_PROFILE="+basic_profile(pl)+";","const BASIC_TEST_PROFILE="+basic_profile(l)+";")
    html=once(html,"const APP_PREVIEW_RENDER_OK="+str(pl["SHELL_APP_RENDER_OK"][1])+";","const APP_PREVIEW_RENDER_OK="+str(l["SHELL_APP_RENDER_OK"][1])+";")
    html=once(html,"0.38 (SDK 0.32 banked emulator preview)",("DOS1d3b" if file_reader else "DOS1d2" if reader else "DOS1d1")+" private no-lease test fixture")
    files={NAME:html.encode(),"ROM-SHA256.txt":(sha(raw)+"\n").encode()}
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(kit,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for name,val in files.items():z.writestr(PREFIX+name,val)
    print("Private candidate ROM",sha(raw),"common",report['common_linked_words'],"page3",report['page3_words'],flush=True)
def main(sdk,font,chromium,reader=False,file_reader=False):
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);kit=d/"test-only.zip";make(sdk,font,kit,reader,file_reader)
        if chromium:
            run(kit,sdk,chromium)
            print("PASS actual four-page "+("DOS1d3b" if file_reader else "DOS1d2" if reader else "DOS1d1")+" offline browser boot and SDK regression; no supplied lease and no metadata-bank staging")
        else:
            from atlasfs import parse_image,update_copy
            html=d/NAME;disk=d/"APPS32.IMG";full=d/"FULL.IMG";inventory=d/"names.json"
            with zipfile.ZipFile(kit) as z:html.write_bytes(z.read(PREFIX+NAME))
            with zipfile.ZipFile(sdk) as z:disk.write_bytes(z.read("Atlas-Native-App-SDK-0.32/APPS32.IMG"))
            original=[e.name for e in parse_image(disk.read_bytes()).entries]
            extra={f"W{i:03}.BAS":b"EXIT 0\n" for i in range(256-len(original))}
            assert not set(extra).intersection(original)
            full.write_bytes(update_copy(disk.read_bytes(),extra))
            names=[e.name for e in parse_image(full.read_bytes()).entries];assert len(names)==256
            inventory.write_text(json.dumps({"original":original,"full":names}))
            here=Path(__file__).parent
            subprocess.run(["node",str(here/"test_dos1d_snapshot_runtime.cjs"),str(html),str(inventory),str(full)],check=True,timeout=300)
            subprocess.run(["node",str(here/"test_sdk10_native_language.cjs"),str(html),str(disk),"32768"],check=True,timeout=300)
            subprocess.run(["node",str(here/"test_native_writer.cjs"),str(html),str(disk)],check=True,timeout=300)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('--chromium',type=Path);p.add_argument('--reader',action='store_true');p.add_argument('--file-reader',action='store_true');a=p.parse_args()
    main(a.sdk,a.font,a.chromium,a.reader,a.file_reader)

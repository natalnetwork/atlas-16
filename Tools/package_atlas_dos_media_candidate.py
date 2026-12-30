"""DOS1f1: exact SDK32/cleanup ROM, isolated emulator media owner only."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from package_atlas_gui_reuse_candidate import write as prior
from atlasfs import build_image,parse_image
ROOT=Path(__file__).resolve().parents[1]
ROM_PIN="857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047"
DISK_PIN="3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51"
ALT_PIN="c24b16f738fe4a5000512cd08e8f650bdaff2ed656fe20644061d88cd8d68f90"
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError(f"media patch anchor {a[:80]!r}: {html.count(a)}")
        html=html.replace(a,b,1)
    core=(ROOT/"Software/simulator/plus_core.js").read_text()
    if html.count(core)!=1:raise ValueError("unexpected prior CPU source")
    provider=(ROOT/"Software/simulator/atlas_immutable_media.js").read_text()
    header=labels["FS_HEADER_BEGIN"]
    m=re.findall(r"bankedDesktop\((\[[0-9,]+\]),25760,9998,",html)
    if len(m)!=1:raise ValueError("unexpected physical ROM record")
    words=json.loads(m[0])
    if len(words)!=57344 or sha(struct.pack("<57344H",*words))!=ROM_PIN or header!=[None,1337]:
        raise ValueError("unexpected ROM or native mount entry")
    # Replace only the exact prior CPU source; default release stays unmodified.
    once(core,provider+"\n"+core)
    once("class AtlasPlusCPU{\n","class AtlasPlusCPU{\n #media=new AtlasImmutableMediaAPI.AtlasImmutableMedia();\n #requestToken=null;\n #requestLBA=0;\n #retired=false;\n #mediaReads=0;\n")
    once("this.pages=new Map();this.disk=null;this.rom=[]","this.pages=new Map();this.rom=[]")
    once(" reset(){\n  this.mem.fill(0);"," reset(){\n  this.#media.rotate();this.#requestToken=null;this.#requestLBA=0;this.#mediaReads=0;\n  this.mem.fill(0);")
    start=html.index(" setDisk(bytes){");end=html.index(" page(index,allocate=false)",start)
    once(html[start:end],""" setDisk(bytes){
  if(this.storageBusy||this.storageDone||this.cycles!==0)throw Error("Reset and finish/ACK guest storage before replacing image");
  this.#media.replace(bytes);
 }
 get disk(){return this.#media.snapshot();}
 get armed(){return this.plus&&this.#media.capture()!==null;}
 get mediaGeneration(){return this.#media.capture()?.generation??0;}
 get mediaReads(){return this.#mediaReads;}
 get requestLBA(){return this.#requestLBA;}
 verifyMediaPin(pin,subtle=globalThis.crypto?.subtle){return this.#media.verifyPinned(pin,subtle);}
 isMediaReceiptCurrent(receipt){return this.#media.isVerified(receipt);}
 retireMedia(){
  // Host reset abandons the old functional CPU, not a physical request.
  this.#media.retire();this.#retired=true;this.#requestToken=null;this.storageLine=null;
  this.storageBusy=this.storageDone=this.storageValid=this.storageReadValid=false;
  this.storageBad=this.storageReject=false;this.storageError=0;
  this.storageDelay=this.storageIndexDelay=0;
 }
""")
    once("this.storageError=0;this.storageLine=null;this.storageIndexDelay=0;return;",
         "this.storageError=0;this.storageLine=null;this.storageIndexDelay=0;this.#requestToken=null;return;")
    once("this.storageError=5;this.storageDelay=0;return;","this.storageError=5;this.storageDelay=0;this.#requestToken=null;return;")
    once("this.requestLBA=this.storageLBAlo+65536*this.storageLBAhi;",
         "this.#requestLBA=this.storageLBAlo+65536*this.storageLBAhi;this.#requestToken=this.#media.capture();")
    start=html.index("   const start=this.requestLBA*512;");end=html.index("   this.storageValid=true;",start)
    once(html[start:end],"""   const token=this.#requestToken;this.#requestToken=null;
   const line=this.#media.readWords(token,this.#requestLBA);
   if(!line){this.storageBad=true;this.storageError=0x0103;return;}
   this.storageLine=line;this.#mediaReads++;
""")
    once(" step(){\n  if(this.pc>=this.rom.length)",f""" step(){{
  if(this.#retired)throw Error("Retired emulator CPU");
  // Actual native new-mount entry, not guest-provided lease fields.
  // Common PC is shared across all instruction banks.
  if(this.plus&&this.pc==={header[1]}){{
   if(this.storageBusy||this.storageDone)throw Error("Pending sector at mount boundary");
   this.#media.rotate();
  }}
  if(this.pc>=this.rom.length)""")
    once("let cpu,running=false,diskBytes=DEMO,","let mediaSelection=null;let cpu,running=false,diskBytes=DEMO,")
    once("function reset(){commandBrowse=0;","function reset(){mediaSelection=null;commandBrowse=0;")
    old='$("disk").onchange=async e=>{const f=e.target.files[0];if(!f)return;if(f.size<512||f.size>32767*512||f.size%512){$("error").textContent="Abbild muss sektoral ausgerichtet sein (512 B bis ca. 16 MiB).";return;}try{diskBytes=new Uint8Array(await f.arrayBuffer());atlasDiskName=f.name;atlasDiskExplicit=true;$("diskname").textContent=f.name+" (nur lesen)";reset();}catch(err){$("error").textContent=err.message;}};'
    new='$("disk").onchange=async e=>{const f=e.target.files[0];if(!f)return;const selection={};mediaSelection=selection;if(f.size<512||f.size>32767*512||f.size%512){$("error").textContent="Abbild muss sektoral ausgerichtet sein (512 B bis ca. 16 MiB).";return;}try{const bytes=new Uint8Array(await f.arrayBuffer());if(mediaSelection!==selection)return;if(bytes.byteLength!==f.size)throw Error("Abbildgröße hat sich geändert");diskBytes=bytes;atlasDiskName=f.name;atlasDiskExplicit=true;$("diskname").textContent=f.name+" (nur lesen)";reset();}catch(err){if(mediaSelection===selection)$("error").textContent=err.message;}};'
    once(old,new)
    once("keyPhase=0;cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true);","keyPhase=0;if(cpu)cpu.retireMedia();cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true);")
    once("editorExportReady()&&cpu.disk instanceof Uint8Array&&cpu.mem[189]===1","editorExportReady()&&cpu.armed&&cpu.mem[189]===1")
    once("DOS1f0 candidate (test only)","DOS1f1 immutable media candidate (test only)")
    return html
def build(sdk,font,out):
    prior(sdk,font,out,dos_cleanup=True)
    original=(out/"APPS32.IMG").read_bytes()
    if sha(original)!=DISK_PIN:raise ValueError("unexpected SDK disk")
    entries={e.name:e.data for e in parse_image(original).entries}
    if "MEDIA.TXT" in entries:raise ValueError("unexpected existing fixture file")
    entries["MEDIA.TXT"]=b"Alternate immutable disk"
    alternate=build_image(entries)
    if sha(alternate)!=ALT_PIN:raise ValueError("unexpected deterministic fixture")
    (out/"ALT.IMG").write_bytes(alternate)
    path=out/"candidate.html"
    labels=json.loads((out/"labels.json").read_text())
    path.write_text(patch(path.read_text(),labels))
    print("PASS isolated media adapter; exact ROM unchanged; disk pin",DISK_PIN)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("font",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();build(a.sdk,a.font,a.out)

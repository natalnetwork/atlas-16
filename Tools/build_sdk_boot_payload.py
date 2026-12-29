#!/usr/bin/env python3
"""Offline candidate payload from one supported exact SDK ZIP, never live MMIO.

Validate all archive payload hashes, the ROM literal and embedded disk
against the standalone disk, then emit a deterministic little-endian
ROM and C header for future separately approved HPS loader testing.
A consistent checksum manifest is not an authenticity/signature proof.
"""
import argparse,base64,hashlib,io,json,os,re,stat,struct,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image

PROFILES={
    "Atlas-Native-App-SDK-0.10/": (32572,"Atlas16-Native-Editor-Runtime-0.16.html","APPS10.IMG",("FORDEMO.BAS",)),
    "Atlas-Native-App-SDK-0.11/": (32728,"Atlas16-Native-Editor-Runtime-0.17.html","APPS11.IMG",("FORDEMO.BAS","WRITER.ATX","LETTER.TXT")),
}
MAX_FILE=12*1024*1024
MAX_TOTAL=48*1024*1024
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read_sdk(archive,expected_sdk_sha=None):
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        require(stat.S_ISREG(meta.st_mode) and meta.st_size<=MAX_TOTAL,"archive not a bounded regular file")
        raw=f.read(MAX_TOTAL+1)
    require(len(raw)<=MAX_TOTAL,"archive too large")
    sdk_hash=sha(raw)
    if expected_sdk_sha is not None:require(sdk_hash==expected_sdk_sha.lower(),"SDK archive SHA256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist();names=[e.filename for e in entries]
        require(len(names)==len(set(names)),"duplicate archive entry")
        require(len(names)<=512 and sum(e.file_size for e in entries)<=MAX_TOTAL,"archive exceeds limits")
        prefixes=[p for p in PROFILES if names and all(n.startswith(p) for n in names)]
        require(len(prefixes)==1,"invalid or mixed SDK profile")
        prefix=prefixes[0]
        rom_words,hname,dname,required_names=PROFILES[prefix]
        for e in entries:
            n=e.filename
            require(n.startswith(prefix) and "\\" not in n and all(x not in ("",".","..") for x in n.split("/")),"invalid archive path")
            require(not e.is_dir() and not e.flag_bits&1 and e.file_size<=MAX_FILE,"invalid archive member")
            kind=stat.S_IFMT(e.external_attr>>16)
            require(kind in (0,stat.S_IFREG),"nonregular archive member")
        require(z.testzip() is None,"archive CRC mismatch")
        files={n[len(prefix):]:z.read(n) for n in names}
    require("SHA256SUMS.txt" in files,"missing integrity manifest")
    checks={}
    for line in files["SHA256SUMS.txt"].decode("utf-8").splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (.+)",line)
        require(m is not None,"invalid integrity line")
        digest,name=m.groups();require(name not in checks,"duplicate integrity name");checks[name]=digest
    require(set(checks)==set(files)-{"SHA256SUMS.txt"},"integrity manifest file set mismatch")
    for n,h in checks.items():require(sha(files[n])==h,"payload digest mismatch: "+n)
    require(hname in files and dname in files,"missing exact runtime or disk")
    html=files[hname].decode("utf-8")
    r=re.findall(r"const ROM=(\[[\d,]+\]);",html)
    require(len(r)==1,"missing or ambiguous ROM literal")
    words=json.loads(r[0])
    require(len(words)==rom_words and all(type(w) is int and 0<=w<=65535 for w in words),"invalid SDK profile ROM words")
    disk=re.findall(r'const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)',html)
    require(len(disk)==1,"missing or ambiguous embedded disk")
    disk_bytes=files[dname]
    require(base64.b64decode(disk[0],validate=True)==disk_bytes,"runtime/disk mismatch")
    parsed=parse_image(disk_bytes)
    require(set(required_names)<={e.name for e in parsed.entries},"missing required native SDK entries")
    rom=struct.pack(f"<{rom_words}H",*words)
    info={"profile":prefix[:-1],"sdk_sha256":sdk_hash,
          "rom_words":rom_words,"rom_sha256_le":sha(rom),"disk_sha256":sha(disk_bytes),
          "disk_sectors":len(disk_bytes)//512,"disk_file":dname,
          "physical_access_allowed":False,"physical_qualification":"unverified; offline extraction only"}
    return words,rom,disk_bytes,info

def build(archive,output,expected_sdk_sha=None):
    output=Path(output)
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    words,rom,disk,info=read_sdk(archive,expected_sdk_sha)
    header=["/* Exact SDK ROM. Little-endian word digest "+info["rom_sha256_le"]+" */",
            "#include <stdint.h>","static const uint16_t atlas_boot_rom[] = {"]
    header.extend("    "+",".join(f"0x{v:04x}" for v in words[i:i+12])+"," for i in range(0,len(words),12));header.append("};")
    outputs={"atlas_boot.rom16le":rom,"atlas_boot_rom.h":("\n".join(header)+"\n").encode(),
             info["disk_file"]:disk,"manifest.json":(json.dumps(info,indent=2,sort_keys=True)+"\n").encode(),
             "READ-ME.txt":b"Offline SDK payload only. No live HPS/MMIO access, FPGA programming, SD writes or physical acceptance.\nFuture hardware test requires separately reviewed board fit, protected memory/loader setup and owner approval.\n"}
    output.mkdir(exist_ok=False)
    created=[]
    try:
        for name,data in outputs.items():
            p=output/name
            with p.open("xb") as f:created.append(p);f.write(data)
    except BaseException:
        for p in created:p.unlink(missing_ok=True)
        output.rmdir()
        raise
    return info
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("output",type=Path);p.add_argument("--expected-sdk-sha256");a=p.parse_args()
    print(json.dumps(build(a.sdk,a.output,a.expected_sdk_sha256),indent=2))

#!/usr/bin/env python3
"""Portable, explicit Qsys generation/review evidence; never programs hardware."""
import argparse,hashlib,json,os,shutil,signal,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
MODULE="atlas_overlay_hps"
OUT="Atlas16-Overlay-Qsys-Evidence.zip"
PREFIX="Atlas16-Overlay-Qsys-Evidence/"
MAX_TOTAL=512*1024*1024
MAX_FILES=12000
FORBIDDEN_SUFFIX={".sof",".rbf",".jic",".pof",".jam",".jbc"}
def sha(data):return hashlib.sha256(data).hexdigest()
def regular(root,rel):
    path=root/rel
    if not all(not (root.joinpath(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts)+1)):
        raise ValueError(f"symlink rejected: {rel}")
    if not path.is_file():raise ValueError(f"not a regular file: {rel}")
    return path
def safe_relative(name):
    rel=PurePosixPath(name)
    if not name or "\\" in name or rel.is_absolute() or ".." in rel.parts or rel.as_posix()!=name or name==".":raise ValueError("invalid relative manifest path")
    return rel
def verify_sources(root):
    manifest=regular(root,PurePosixPath("SHA256SUMS.txt"))
    if manifest.stat().st_size>1_000_000:raise ValueError("manifest too large")
    seen=set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest,name=line.split("  ",1);rel=safe_relative(name)
        if name in seen or len(digest)!=64 or not all(c in "0123456789abcdef" for c in digest):raise ValueError("invalid source manifest")
        path=regular(root,rel)
        if path.stat().st_size>MAX_TOTAL or sha(path.read_bytes())!=digest:raise ValueError(f"source hash mismatch: {rel}")
        seen.add(name)
    required={MODULE+".qsys",MODULE+"_source.json","RUN-QSYS.py","review-tools/Tools/review_overlay_qsys_files.py"}
    if not required<=seen:raise ValueError("incomplete source manifest")
    # Check extra source IPs as well; do not generate against hidden IP.
    actual=set()
    for path in (root/"ip").rglob("*"):
        if path.is_symlink():raise ValueError("symlink in IP search tree")
        if path.is_dir():continue
        if not path.is_file():raise ValueError("nonregular IP source")
        actual.add(path.relative_to(root).as_posix())
    if actual!={n for n in seen if n.startswith("ip/")}:raise ValueError("extra or missing IP source")
    return sha(manifest.read_bytes()),seen
def find_tool(explicit):
    if explicit:
        p=Path(explicit).expanduser()
        if not p.is_file() or not os.access(p,os.X_OK):raise ValueError("qsys-generate path is not executable")
        return p.resolve()
    # Prefer the known Standard 25.1 Lite profile, then explicit
    # environment installation and PATH as fallbacks.
    choices=[Path.home()/prefix/"25.1std/quartus/sopc_builder/bin/qsys-generate" for prefix in ("altera_lite","intelFPGA_lite")]
    qroot=os.environ.get("QUARTUS_ROOTDIR")
    if qroot:choices.append(Path(qroot)/"sopc_builder/bin/qsys-generate")
    found=shutil.which("qsys-generate")
    if found:choices.append(Path(found))
    for p in choices:
        if p.is_file() and os.access(p,os.X_OK):return p.resolve()
    return None
def generated_files(root):
    # A very narrow allowlist: exact profile output only, not Downloads,
    # environment, user's SD card, or unrelated files in this directory.
    names=["SHA256SUMS.txt",MODULE+"_source.json"]
    for rel in (MODULE+".sopcinfo",MODULE+"/atlas_overlay_hps_generation.rpt",MODULE+"_generation.rpt","qsys-generate.log"):
        p=root/rel
        if p.exists() or p.is_symlink():names.append(rel)
    gen=root/MODULE/"synthesis"
    if gen.exists() or gen.is_symlink():
        if gen.is_symlink() or gen.parent.is_symlink() or not gen.is_dir():raise ValueError("unsafe synthesis directory")
        for p in sorted(gen.rglob("*")):
            if p.is_symlink():raise ValueError(f"symlink rejected: {p.relative_to(root)}")
            if p.is_dir():continue
            if not p.is_file():raise ValueError("nonregular generated artifact")
            names.append(p.relative_to(root).as_posix())
    result={}
    size=0
    for name in sorted(set(names)):
        rel=safe_relative(name);p=regular(root,rel)
        if p.suffix.lower() in FORBIDDEN_SUFFIX:raise ValueError("unexpected programming image; evidence cannot include it")
        size+=p.stat().st_size
        if size>MAX_TOTAL or len(result)>=MAX_FILES:raise ValueError("generated evidence exceeds archive limit")
        result["source-SHA256SUMS.txt" if name=="SHA256SUMS.txt" else name]=p
    return result
def run_generation(root,tool,timeout):
    log=root/"qsys-generate.log"
    if log.exists() or log.is_symlink() or (root/MODULE).exists() or (root/MODULE).is_symlink() or (root/(MODULE+".sopcinfo")).exists() or (root/(MODULE+".sopcinfo")).is_symlink():
        raise ValueError("existing generated output/log: use --collect-only or a fresh extraction")
    args=[str(tool),MODULE+".qsys","--synthesis=VERILOG","--search-path="+str(root/"ip/**/*")+",$"]
    print("Generating Qsys source on this PC only (no FPGA programming).",flush=True)
    with log.open("xb") as f:
        proc=subprocess.Popen(args,cwd=root,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:return proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait();f.write(b"\nGeneration timeout.\n");return 124
def review(root):
    script=root/"review-tools/Tools/review_overlay_qsys_files.py"
    try:
        job=subprocess.run([sys.executable,str(script),str(root)],cwd=root,capture_output=True,timeout=180)
        log=job.stdout+b"\n"+job.stderr
        if len(log)>5_000_000:raise ValueError("unexpected review output size")
        try:
            txt=job.stdout.decode("utf-8");out=json.loads(txt[txt.rfind("\n{")+1:] if "\n{" in txt else txt)
        except (UnicodeError,json.JSONDecodeError):out={}
        success=(job.returncode==0 and out.get("status")=="overlay_generated_review_only" and out.get("physical_access_allowed") is False)
        return job.returncode,success,log,out if success else {}
    except subprocess.TimeoutExpired:return 124,False,b"Structural review timed out.\n",{}
def pack(root,files,evidence,review_log,review_out):
    out=root/OUT
    if out.exists() or out.is_symlink():raise ValueError("result ZIP already exists; preserve it")
    payload={"EVIDENCE.json":json.dumps(evidence,indent=2,sort_keys=True).encode()+b"\n","overlay-generated-review.log":review_log}
    if review_out:payload["overlay-generated-review.json"]=json.dumps(review_out,indent=2,sort_keys=True).encode()+b"\n"
    if set(payload)&set(files):raise ValueError("evidence name collision")
    # Store only allowlisted data and a hash for every member; build in a
    # temporary file, then link exclusively so nothing is overwritten.
    with tempfile.TemporaryDirectory(prefix=".atlas-evidence-",dir=root) as tmp:
        part=Path(tmp)/OUT;sums=[]
        with zipfile.ZipFile(part,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name in sorted(set(files)|set(payload)):
                data=payload[name] if name in payload else files[name].read_bytes()
                z.writestr(PREFIX+name,data);sums.append(f"{sha(data)}  {name}\n")
            z.writestr(PREFIX+"SHA256SUMS.txt","".join(sums).encode())
        with zipfile.ZipFile(part) as z:
            if z.testzip() is not None:raise ValueError("result ZIP verification failed")
            for line in sums:
                digest,name=line.strip().split("  ",1)
                if sha(z.read(PREFIX+name))!=digest:raise ValueError("result ZIP hash mismatch")
        os.link(part,out)
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group();mode.add_argument("--generate",action="store_true");mode.add_argument("--collect-only",action="store_true")
    p.add_argument("--qsys-generate");p.add_argument("--timeout",type=int,default=1800);a=p.parse_args()
    # The runner is installed at the root of the source-only ZIP.
    root=Path(__file__).resolve().parent
    try:
        if not 30<=a.timeout<=3600:raise ValueError("timeout must be 30..3600 seconds")
        pin,source_names=verify_sources(root)
        tool=None if a.collect_only else find_tool(a.qsys_generate)
        if not a.generate and not a.collect_only:
            print("Source hashes passed. No generation or FPGA access.")
            if tool is None:print("qsys-generate not found. Use --qsys-generate /path/to/qsys-generate");return 2
            print("qsys-generate:",tool)
            print("Run python3 RUN-QSYS.py --generate to generate and package evidence.")
            return 0
        if (root/OUT).exists() or (root/OUT).is_symlink():raise ValueError("result ZIP already exists; preserve it")
        if a.generate and tool is None:raise ValueError("qsys-generate not found; supply --qsys-generate")
        code=run_generation(root,tool,a.timeout) if a.generate else None
        files=generated_files(root)  # Reject symlinks before the reviewer reads.
        # Review a private, bounded snapshot of exactly the allowlisted
        # generated artifacts. A late local edit cannot make a successful
        # review refer to different bytes than those in the result ZIP.
        with tempfile.TemporaryDirectory(prefix="atlas-qsys-review-snapshot-") as tmp:
            snapshot=Path(tmp)/"source";snapshot.mkdir()
            archived={}
            for name,path in files.items():
                target=snapshot/("SHA256SUMS.txt" if name=="source-SHA256SUMS.txt" else name)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,target)
                archived[name]=target
            source_ok=True
            try:
                current_pin,current_names=verify_sources(root)
                if (current_pin,current_names)!=(pin,source_names):raise ValueError("source manifest changed")
                for name in sorted(source_names):
                    target=snapshot/name
                    if target.exists():continue
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(regular(root,safe_relative(name)),target)
                if verify_sources(snapshot)!=(pin,source_names):raise ValueError("source snapshot changed")
            except (ValueError,OSError):source_ok=False
            rev,success,log,detail=(None,False,b"Generation failed; review skipped.\n",{}) if code not in (0,None) else (None,False,b"Source changed; review skipped.\n",{}) if not source_ok else review(snapshot)
            status="generation_failed" if code not in (0,None) else "source_changed" if not source_ok else "overlay_generated_review_only" if success else "structural_review_failed"
            e=dict(status=status,physical_access_allowed=False,generation_exit_code=code,review_exit_code=rev,source_manifest_sha256=pin,source_unchanged=source_ok,mode="generate" if a.generate else "collect_only",generated_axi_completion_proven=False,upstream_drained_proven=False)
            result=pack(root,archived,e,log,detail)
        print(f"{status}: {result.name}")
        print("Share the result ZIP for structural review. No FPGA programming or physical access.")
        return 0 if success else 1
    except (ValueError,OSError,zipfile.BadZipFile) as exc:print("FAIL:",exc,file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())

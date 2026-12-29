"""Exact SDK payload bind, tamper rejection and exclusive output."""
import argparse,hashlib,platform,struct,subprocess,tempfile,warnings,zipfile
from pathlib import Path
from build_sdk_boot_payload import build
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path,nargs="?",default=ROOT.parent/"checkpoints/Atlas-Native-App-SDK-0.10.zip");a=p.parse_args();sdk=a.sdk
    with zipfile.ZipFile(sdk) as z:
        root=z.namelist()[0].split("/")[0]+"/"
    profiles={"Atlas-Native-App-SDK-0.10/":(32572,"APPS10.IMG"),"Atlas-Native-App-SDK-0.11/":(32728,"APPS11.IMG")}
    words,disk_name=profiles[root]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);out=p/"payload"
        info=build(sdk,out)
        rom=(out/"atlas_boot.rom16le").read_bytes()
        assert len(rom)==words*2 and info["rom_words"]==words
        assert hashlib.sha256(rom).hexdigest()==info["rom_sha256_le"]
        assert info["disk_sha256"]==hashlib.sha256((out/disk_name).read_bytes()).hexdigest()
        assert info["physical_access_allowed"] is False
        header=(out/"atlas_boot_rom.h").read_text()
        assert info["rom_sha256_le"] in header
        import re
        assert [int(w,16) for w in re.findall(r"0x([0-9a-f]{4})",header)]==list(struct.unpack(f"<{words}H",rom))
        try:build(sdk,out)
        except FileExistsError:pass
        else:raise AssertionError("existing output overwritten")
        # CRC-correct archive with altered disk but original digest list.
        for mode in ("tamper","duplicate","traversal","missing","mixed_profile","unknown_profile"):
            f=p/(mode+".zip")
            with zipfile.ZipFile(sdk) as z,zipfile.ZipFile(f,"w") as w:
                for n in z.namelist():
                    data=z.read(n)
                    if mode=="missing" and n.endswith("/"+disk_name):continue
                    if mode=="tamper" and n.endswith("/"+disk_name):data=data[:-1]+bytes([data[-1]^1])
                    if mode=="mixed_profile" and n.endswith("/"+disk_name):n=n.replace(root,"Atlas-Native-App-SDK-0.99/",1)
                    if mode=="unknown_profile":n=n.replace(root,"Atlas-Native-App-SDK-0.99/",1)
                    w.writestr(n,data)
                if mode=="duplicate":
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore",UserWarning);w.writestr(z.namelist()[0],z.read(z.namelist()[0]))
                if mode=="traversal":w.writestr("../evil",b"unsafe")
            try:build(f,p/mode)
            except ValueError:pass
            else:raise AssertionError("accepted "+mode)
            assert not (p/mode).exists()
        # Even a recomputed checksum list is not proof of a known SDK.
        # ROM/disk pairing independently verified before producing output.
        bad=p/"wrong_pair.zip"
        with zipfile.ZipFile(sdk) as z,zipfile.ZipFile(bad,"w") as w:
            files={n:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
            n=root+disk_name;files[n]=files[n][:-1]+bytes([files[n][-1]^1])
            files[root+"SHA256SUMS.txt"]="".join(f"{hashlib.sha256(v).hexdigest()}  {k[len(root):]}\n" for k,v in sorted(files.items())).encode()
            for n,v in files.items():w.writestr(n,v)
        try:build(bad,p/"wrong")
        except ValueError:pass
        else:raise AssertionError("accepted mismatched embedded disk")
        assert not (p/"wrong").exists()
        # No symlink input or caller-expected SHA mismatch.
        link=p/"link.zip";link.symlink_to(sdk.resolve())
        try:build(link,p/"link-out")
        except OSError:pass
        else:raise AssertionError("symlink accepted")
        try:build(sdk,p/"hash-out","0"*64)
        except ValueError:pass
        else:raise AssertionError("expected SHA mismatch accepted")
        assert not (p/"link-out").exists() and not (p/"hash-out").exists()
        # Exact ROM header compiles in existing protected fixed-ROM loader.
        # Execute only a non-ARM binary; never open /dev/mem or real HPS.
        src=ROOT/"Software/tools";binary=p/"loader"
        common=["cc","-std=c11","-O2","-Wall","-Wextra","-Werror",
            '-DATLAS_EXPECTED_RBF_SHA256="'+("a"*64)+'"',
            "-DATLAS_ENABLE_FULL_BOOT","-DATLAS_ENABLE_FULL_EXCHANGE",
            '-DATLAS_ROM_HEADER="'+str(out/"atlas_boot_rom.h")+'"',
            *(str(src/n) for n in ("atlas_ddr_full_mmio.c","atlas_ddr_full_host.c","atlas_hps_loader.c",
            "atlas_full_mmio_policy.c","atlas_ddr_interactive.c","atlas_ddr_exchange.c","atlas_sector_service.c",
            "atlas_disk_image.c","atlas_linux_mouse.c","atlas_mouse_input.c","atlas_terminal_input.c"))]
        subprocess.run(common+["-o",str(binary)],check=True)
        subprocess.run(common+["-D__arm__","-fsyntax-only"],check=True)
        if platform.machine() not in ("armv7l","armv6l","arm"):
            result=subprocess.run([str(binary),"--boot-confirmed-full","12345678-1234-1234-1234-123456789abc","a"*64,"--start-exchange",str(out/disk_name),"-"],capture_output=True,text=True)
            assert result.returncode==3 and "no MMIO opened" in result.stderr
        load_test=p/"load_test"
        subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                        f"-DATLAS_EXPECTED_ROM_WORDS={words}",
                        '-DATLAS_ROM_HEADER="'+str(out/"atlas_boot_rom.h")+'"',
                        str(ROOT/"Tools/test_sdk_boot_payload_load.c"),
                        str(src/"atlas_ddr_full_host.c"),str(src/"atlas_hps_loader.c"),"-o",str(load_test)],check=True)
        subprocess.run([str(load_test)],check=True)
        print("PASS exact SDK boot payload header/ROM/disk, exclusive outputs, 9 rejected defects, exact C loader compile and non-ARM denial")
if __name__=="__main__":main()

#!/bin/sh
# READ-ONLY live HPS evidence capture. Does not read /dev/mem, write sysfs,
# change boot config, issue bridge commands, or activate DDR. Send the
# result only to the project owner. An explicit --fixture is TEST ONLY.
set -eu
if [ "$#" -eq 3 ] && [ "$1" = --fixture ]; then
    root=$2;out=$3;kind=synthetic-fixture;arch=armv7l;release=fixture
elif [ "$#" -eq 1 ]; then
    root=;out=$1;kind=live-read-only;arch=$(uname -m);release=$(uname -r)
else
    echo 'Usage: collect_hps_boot_evidence.sh NEW_OUTPUT_DIR' >&2;exit 2
fi
case "$arch" in armv7*|armv8l) ;; *) echo 'Not a Cyclone V HPS ARM system; run on the DE10-Nano, not your desktop.' >&2;exit 2;; esac
if [ -d "$root/sys/firmware/devicetree/base" ]; then dt="$root/sys/firmware/devicetree/base"
elif [ -d "$root/proc/device-tree" ]; then dt="$root/proc/device-tree"
else echo 'No live device tree available.' >&2;exit 2;fi
[ -r "$dt/model" ] && [ -r "$dt/compatible" ] || { echo 'Device tree identity missing.' >&2;exit 2; }
model=$(tr '\000' ' ' < "$dt/model")
compatible=$(tr '\000' ' ' < "$dt/compatible")
if ! printf '%s %s\n' "$model" "$compatible" | grep -Eiq 'de10[-_ ]?nano'; then
    echo 'DE10-Nano identity not found; no evidence collected.' >&2;exit 2
fi
[ ! -e "$out" ] || { echo 'Output already exists; choose a fresh directory.' >&2;exit 2; }
mkdir -p "$out/device-tree"
out=$(cd "$out" && pwd -P)
{
    printf 'kind=%s\narch=%s\nkernel=%s\nmodel=%s\ncompatible=%s\n' "$kind" "$arch" "$release" "$model" "$compatible"
    printf 'memory-related command line: '
    if [ -r "$root/proc/cmdline" ]; then tr ' ' '\n' < "$root/proc/cmdline" | grep -E '^(mem|memmap|cma)=' | tr '\n' ' ' || :;fi
    printf '\n'
    if [ -r "$root/proc/meminfo" ]; then grep -E '^(MemTotal|MemAvailable|MemFree|CmaTotal|CmaFree):' "$root/proc/meminfo" || :;fi
    # Dedicated boot profile markers only; never export unrelated process
    # names, environment variables, credentials or other file hashes.
    rp=unavailable
    if [ -r "$root/etc/atlas16-boot-profile" ]; then
        x=$(cat "$root/etc/atlas16-boot-profile")
        [ "$x" != diagnostic-ddr-v1 ] || rp=$x
    fi
    printf 'root-profile=%s\n' "$rp"
    bid=unavailable
    if [ -r "$root/proc/sys/kernel/random/boot_id" ];then
        x=$(cat "$root/proc/sys/kernel/random/boot_id")
        if printf '%s\n' "$x" | grep -Eq '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$';then bid=$x;fi
    fi
    printf 'boot-id=%s\n' "$bid"

    count=0;observed=0
    for p in "$root"/proc/[0-9]*/comm;do
        if [ -r "$p" ] && x=$(cat "$p" 2>/dev/null);then
            observed=$((observed+1));[ "$x" != MiSTer ] || count=$((count+1))
        fi
    done
    if [ "$observed" -gt 0 ];then printf 'mister-process-count=%s\n' "$count"
    else printf 'mister-process-count=unavailable\n';fi
    rbf=unavailable
    if [ "$rp" = diagnostic-ddr-v1 ] && [ -f "$root/media/fat/menu.rbf" ] && command -v sha256sum >/dev/null 2>&1;then
        if x=$(sha256sum "$root/media/fat/menu.rbf" 2>/dev/null);then
            x=${x%% *};if printf '%s\n' "$x" | grep -Eq '^[0-9a-f]{64}$';then rbf=$x;fi
        fi
    fi
    printf 'menu-rbf-sha256=%s\n' "$rbf"
    printf '\nFPGA bridge/manager state (read only):\n'
    found=0
    for p in "$root"/sys/class/fpga_bridge/*/state "$root"/sys/class/fpga_manager/*/state; do
        if [ -r "$p" ]; then found=1;printf '%s: ' "$(basename "$(dirname "$p")")";cat "$p";fi
    done
    [ "$found" = 1 ] || echo 'No readable state class found (may be older kernel).'
} > "$out/identity-and-state.txt"
if [ -r "$root/proc/iomem" ]; then
    grep -Ei 'system ram|reserved|kernel (code|data|bss)|cma|sdram|framebuffer|fpga|hps|ocram|on-chip' "$root/proc/iomem" > "$out/iomem-memory.txt" || :
else echo 'Unavailable' > "$out/iomem-memory.txt";fi
if [ "$kind" = live-read-only ]; then
    if dmesg >/dev/null 2>&1;then
        dmesg 2>/dev/null | grep -Ei 'reserved memory|reserved mem|OF: reserved|CMA:|memblock|DD[Rr][23]|sdram|fpga.*bridge|Memory: [0-9]' > "$out/boot-memory.txt" || :
    else echo 'dmesg unavailable; kernel evidence still needed.' > "$out/boot-memory.txt";fi
else echo 'Synthetic fixture; no real boot log.' > "$out/boot-memory.txt";fi
# Retain only memory topology, reservation, identity and ownership
# properties; do not copy credentials, serial numbers or MAC addresses.
(cd "$dt" && find . -type f | while IFS= read -r file;do
    case "$file" in
        ./model|./compatible|./'#address-cells'|./'#size-cells'|./memory/*|./memory@*/*|./chosen/atlas16,boot-profile|./reserved-memory/*|*/phandle|*/linux,phandle|*/memory-region|*/compatible|*/status)
            # Memory/reserved-memory subtrees contain relevant topology;
            # do not collect unrelated data outside this explicit set.
            dest="$out/device-tree/${file#./}"
            mkdir -p "$(dirname "$dest")";cp "$file" "$dest";;
    esac
done)
printf 'Read-only evidence saved in %s\nNo MMIO, boot configuration or FPGA changes made. This is not permission to access DDR.\n' "$out"

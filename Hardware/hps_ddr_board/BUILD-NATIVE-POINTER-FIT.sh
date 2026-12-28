#!/usr/bin/env bash
# Source-only, generate and compile. Never program or access HPS.
set -euo pipefail
cd -- "$(dirname -- "$0")"
QROOT="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}"
QSYS="$QROOT/sopc_builder/bin/qsys-generate"
QUARTUS="$QROOT/bin/quartus_sh"
test -x "$QSYS" && test -x "$QUARTUS" || { echo 'Quartus Lite 25.1 path missing; set QUARTUS_ROOTDIR to quartus directory.' >&2; exit 2; }
for ip in pll/atlas_text_pixel_pll.qip pll/atlas_audio_pll.qip; do
    test -s "$ip" || { echo "Missing genuine generated PLL: $ip" >&2; exit 2; }
done
if [[ ! -e qsys/atlas_ddr_hps.sopcinfo && ! -e qsys/atlas_ddr_hps ]]; then
    (cd qsys && "$QSYS" atlas_ddr_hps.qsys --synthesis=VERILOG --search-path="$PWD/ip/**/*,\$" 2>&1 | tee qsys-generate.log)
fi
python3 Tools/review_pointer_qsys_files.py qsys | tee qsys-review.json
"$QUARTUS" --flow compile atlas_hps_native_pointer_fit 2>&1 | tee compile.log
echo 'Fit only. Send output_files_HPS_NATIVE_POINTER and PLL/Qsys generation logs; do not program.'

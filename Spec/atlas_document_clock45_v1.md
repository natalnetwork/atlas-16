# Document v4: source-only 45 MHz system profile

The full R8 fit missed 50 MHz at 100 °C (setup -0.391 ns, TNS -1.145 ns) and at the cold corner (-0.004 ns). A stable real clock with margin is more useful than repeated seed searches. 45 MHz gives 22.222 ns period rather than 20 ns; the expected extra 2.222 ns is arithmetic, **not** a new measured slack. System clock, native video pixel clock, and HPS hard DDR clocks remain distinct. The exact R1 physical ROM720 shell and VERSION were seen at 50 MHz; that demonstrated native execution, not a full Document/HPS configuration.

## Exact source deltas and clock-dependent endpoints

- Exact original R8 kit SHA-256 `413c4a8eeae2f246ff502daa49bfa4042bce9a672583eabb21afaccc27358668`. Preserve its sector-store optimization, all original RTL except the four explicitly patched files, existing memory pins, and protected board service architecture. Do not silently substitute the later general RTL variant for the archived R8 top.
- Physical `CLOCK_50` is reference only. `atlas_system_pll` must be a **real** vendor-generated 50 → 45 MHz integer-N PLL; `atlas_text_pixel_pll` is the actual previously generated independent 74.242424 MHz PLL for native 1280×720. The qualified system clock drives all fabric and Qsys clock conduits; the HPS 25 MHz DDR reference and 400 MHz DDR memory frequency remain unchanged. The system PLL raw lock gates the existing asynchronous-assert/three-cycle-release reset qualifier. External HPS-lifetime/port-reset behavior still needs actual generated and board review. No HPS direct control or media access is authorized by this source step.
- Qsys source: ten exact metadata values changed 50M → 45M, all other source elements identical. `d06221ba805c90e5c93904625fd5f987f2c3aeb1cad946e1831adc283895483d`. From actual previous `.sopcinfo`, 26 exact generated clock metadata fields must change; 50 MHz internal HPS NAND clock must stay 50 MHz and DDR 25/400 MHz stay unchanged. `review_atlas_document_clock45_qsys.py` will reject stale or corrupt frequency evidence. It does not invent a generated netlist.
- The 90,112-word protected Document ROM has exactly four clock-immediate changes (indices 1170, 6011, 65877, 68270); no other instruction/labels change. Old SHA `e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7`, candidate `32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9`. Timer 44,999 reload yields 1 ms; beep 22,500 clocks half period yields 1 kHz; asynchronous guard checks adjusted. UART 390 clocks/bit, MIDI 1,440 clocks/bit, RTC 45M ticks/s, supervisor heartbeat 225M ticks = 5 s; HDMI I2C half-period 225 clocks, 4,000 phase waits unchanged, HPD check polling 4.5M clocks, settle 225,000 clocks.
- Source and host C witness are compile-time clock-profile-specific, never accepting both native ROM pins in one build. Host `ATLAS_SYSTEM_CLOCK_HZ=45000000` targets only candidate digest; default remains existing 50 MHz. Existing 50 MHz public release is not repinned to candidate. No runtime override. Hardware 45 profile selection is only valid for document profile.
- Native pixel rendering is newly enabled for full candidate; explicit dependencies and font included. 45 MHz candidate is video-only; digital HDMI sound remains a separate qualification. The new isolated R2 cold-start status sequencer is integrated at the 45 MHz system clock. Generated-clock SDC checks actual clock periods/targets, native HDMI half-cycle output delay; no synthetic clock period relaxation or blanket asynchronous cuts. Actual CDC endpoints and all reports remain open.

## Reproducible logical tests

`Tools/test_atlas_45mhz_profile.py` generated the exact prior ROM and Qsys source; passed ten verified Qsys deltas, six invalid Qsys variants rejected, four exact ROM word deltas, eight invalid ROM variants rejected, independently executed timer/BEEP/guard instruction segments. `Tools/test_atlas_45mhz_consumers.py`: 8 actual receiver/timer/RTC checks. `Tools/test_atlas_native720_top.py`: actual native top at both physical nominal simulation ratios, 50 MHz 2,670,750 checks, 45 MHz 2,457,143 checks; identical 28,898 native reads, 16 sprite reads, 446,431 video beats. The testbench tracks accepted requests through revoke and DRAIN rather than erroneously requiring a still-enabled window for an already accepted request; no guard RTL change.

Actual typed ROM loading/readback with clock profile 45 (logical CPU execution, not a physical 45 MHz clock measurement): exact new image 180,228 transactions / 5,322,466 checks, 129 native retirements; exact old 50 image 180,228 transactions / 5,322,447 checks, zero retirements. Both C host witness builds, 56 checks each and 25 fault classes fail closed including other-clock ROM. `Tools/test_prepare_atlas_document_clock45.py` elaborated exact candidate sources against 144 **old** actual generated Qsys port declarations and empty PLL declarations, not generated 45 MHz Qsys, adding native dependency closure without changing original R8 files. Clock metadata reviewer rejected old generated 50-MHz metadata and four synthetic corrupt variants; system-PLL reviewer rejected six invalid profiles, synthetic valid profile checked structurally only. Relevant independent tests of the 720p cold status engine are in `atlas_rom720_hdmi_cold_start_v1.md`.

## Private generation kit

`Tools/package_atlas_document_clock45.py`: exact 126-file source-only bundle; main script `bash run.sh` calls Qsys generation and attempts vendor `ip-generate` in separate directories, collects each evidence archive even on failure. Parameters based on [Altera's PLL CLI example](https://community.altera.com/kb/knowledge-base/how-can-i-generate-the-pll-intel%C2%AE-fpga-ip-using-a-script-or-the-command-line-int/341016) and actual 25.1 generated QIP parameter names. No claimed availability or output of `ip-generate` until user runs it. Previous actual pixel PLL copied privately; no protected vendor code committed. Kit SHA-256 `262572042b55fdee318f8dc53192a65526a79e817ebae977d048cb588f5f6c11`. Candidate ROM file not permitted for old build. The new actual Qsys and true system PLL outputs must be independently reviewed before producing fitter package. Then Map/Fit/STA actual all-corner check, CDC/reset/HPS bridge/boot lifetime inspection, driver compile/profile verification, and separate physical onboarding. No .sof or .rbf included and no physical access authorized.

Reverse cross-profile protection also passed: a 50-MHz hardware identity refused the exact new 45-MHz ROM after all 180,228 typed operations and 5,322,447 checks; zero retirements. Both cross-clock directions are now demonstrated in the isolated typed loader model, not actual board timing.

## AFSM5 actual Fit evidence reviewer (prepared, not a measured result)

The read-only `Tools/review_atlas_document45_hid_fit.py` accepts the
returned Fit evidence archive and the **exact locally issued** AFSM5 Fit
kit. It independently checks the source manifest, the one allowed
Quartus-version QSF annotation, the corrected physical ROM pin, QMR3
five-window inventory and generated Qsys and PLL review bindings,
Map/Retention/Fit/STA exit ordering, and the actual report completion
records. It extracts the actual generated system and pixel clock
names from the report, requiring distinct 45 MHz and 74.242424 MHz
PLL clocks, plus the 50 MHz input reference and matching HDMI-forward
clock. It uses actual report slack, HPS margin rows and all 172 pin
assignments without treating successful process exit as timing closure.
Map evidence is checked for the retained 90,112-word overlay, CPU,
bridge, typed HID MMIO and HID gate; absent/ambiguous evidence is a
blocker, not inferred retention. No archive member is executed.

```sh
python3 Tools/review_atlas_document45_hid_fit.py FIT-EVIDENCE.tar.gz EXACT-ISSUED-FIT-KIT.zip
python3 Tools/test_review_atlas_document45_hid_fit.py
```

30 synthetic scenarios passed, including wrong clocks, incomplete or
negative timing, HPS margins, missing HID/pins, altered QMR3 and source
metadata, failed tool sequencing and malformed archives. The legacy
AFSM evidence review regression passed unchanged. Actual Qsys and
system PLL generation, Map/Fit/TimeQuest, unconstrained path/CDC review,
target provider and board test are still outstanding. Even a positive
reported Fit candidate grants no hardware access or programming approval.

### Actual generated 45 MHz profile and next CDC evidence gate (2027-01-01)

The actual Quartus 25.1 generation archives have been reviewed. The
26 fabric clock fields were checked at 45 MHz, HPS DDR remains 400 MHz
with 25 MHz reference and unchanged 50 MHz NAND reference. The generated
system has four reviewed relative windows, 36 native AXI signals and
256-bit DDR data. The separately generated standalone system PLL uses
50 MHz reference, 45 MHz output, zero phase and 50% duty. Quartus exited
successfully; its standalone assignment-only QIP does not itself list
the single Verilog wrapper. The reviewer accepts only the exact checked
pair of hashes, and the source-pinned Fit QSF explicitly declares the
wrapper. The actual generated output is not checked into the public repo.
The fit-only kit's 250 manifest entries were revalidated; no bitstream
included, and no vendor fitter result yet.

After the real fit, `Tools/package_atlas_document45_cdc.py` binds every
original source and returned report to the exact successful Map/Fit/STA
archive, and requires the two actual derived clocks, retained overlay/
CPU/HID and intended pins. It permits negative timing for diagnosis only.
No source edits, synthesis, fitter, assembler or hardware programming.
The clock names are taken from the reported clock inventory, not guessed;
the generated Tcl checks unique selection. Collect 43 detail operations:
unconstrained and clock-transfer maps, actual fitted register inventory,
four process/temperature corners of MTBF and minimum pulse width, plus
setup/hold/recovery/removal paths to both system and pixel clocks.
Every source and original report is checked before and after TimeQuest.
The reviewer checks the prior archive identity, all returned report
statuses and corner labels, register inventory/MTBF membership and
unconstrained counts against the original report. A completed diagnostic
is not a timing waiver, actual async loss slot qualification, HPS lifetime
proof, physical access authorization or boot release. Synthetic tests
cover incorrect inputs, changed local files/reports, exact observed
Quartus version annotation, negative timing, ambiguous clocks and Tcl
failure preservation; actual vendor execution is pending.

### Actual first 45 MHz/720p AFSM5 Fit (2027-01-01)

Actual Quartus synthesis, Fitter and TimeQuest all exited zero; exact
input integrity and all 172 pin assignments match. The overlay, CPU,
bridge, typed HID MMIO (155 registers) and HID gate (66) are retained.
The actual Map uses the generated hierarchy `typed_hid.hid` rather
than the abbreviated synthetic test label; the parser now binds the
entity name and its full authority-provider hierarchy. Use of
16,643/41,910 ALMs, 294/553 RAM blocks, 2/112 DSPs and two PLLs was
reported. The vendor HPS memory aggregate margin table has no negative
entries; this is not a waiver of individual paths.

The overall setup/recovery checks did **not** pass: worst reported setup
−7.213 ns to pixel, −5.410 ns to system, and pixel recovery −8.272 ns at
100°C. Hold worst +0.076 ns. All twelve negative timing summary rows
are retained in the normalized evidence. Same-clock Fmax at 100°C:
system 47.25 MHz, pixel 72.35 MHz (less than required 74.242424).
The real report lists 33,495 rising-edge paths system→pixel and 107
pixel→system; a broad clock-group exemption is not justified. The
full detailed paths and reset endpoints must be reviewed first;
same-domain pixel timing also still needs improvement. Three
unconstrained clocks remain. No SOF/boot/provider approval.

The exact source/fit-bound CDC detail package was produced. Its Tcl
enumerates clocks and compares their literal names, including the
actual bracketed PLL hierarchy, rather than accidentally interpreting
an exact clock name as a glob. This preserves deliberate diagnostics
of cross-domain paths and recovery/removal; actual detailed TimeQuest
results still pending.

### Actual detailed reports, independent source postcheck, R2 candidate

All 43 actual report operations completed (TimeQuest exit zero), with
46,824 fitted register names. TimeQuest appended only the same literal
`LAST_QUARTUS_VERSION` annotation to QSF. The returned QSF was compared
byte-for-byte, then an independent hash check of all 322 source,
original Fit and detail report files ran directly on the connected
build PC: every hash matched. Only that exact metadata delta was
permitted. Four-corner MTBF lists six chains per corner, design MTBF
not calculated. No accepted timing waiver or physical boot claim.

At 100°C, all 80 worst system→pixel setup paths in the targeted report
were sprite-cache metadata, dominated by a producer frame-ID
comparator driving the large cross-clock output mux. Pixel→system
top 80: 51 frame mailboxes, 24 raster-progress snapshot, and five
single-bit/slot/other mailbox endpoints. Four negative pixel recovery
paths were the two raw reset sources to the two explicit asynchronous
reset conditioners. The observed recovery worst remains −8.272 ns.

R2 introduces a one-pixel-edge metadata capture after the existing
two-flop request synchronizer, before comparison/active-bank mux.
Immutable producer ownership is unchanged; no acknowledgement until
the existing active/stale/duplicate retirement. Both native scaled
720p full sprite tests passed 9,280,573 and 9,280,575 checks, respectively.
The first old RTL trial failed the explicit dedicated capture-edge
assertion, corrected RTL passed. Generic Yosys IR shows all 1,056
metadata bits registered at the pixel-domain read boundary, no
combinational SCC; not a vendor timing result.

The timing-only candidate scopes 28 single-bit-control/raw reset
relationships and nine immutable bundle groups to audited endpoint
names and actual clock ownership. First synchronizer stage only is
excepted. Local downstream stages, second sync FF, compositor and
raster arithmetic remain timed. Raw reset exceptions only bind the
two observed sources to their explicit async conditioners; downstream
reset and pulse-width qualification remain open. Bundle conditions:
maximum 0.5 receiving period, minimum −1 period and maximum inter-bit
skew 0.25 period, requiring actual route/settling review. Missing or
ambiguous collection or wrong domain fails the SDC before any exception
is applied. Tcl stub against actual prior names plus explicitly
synthetic captured names passes 28/9 groups and three wrong-domain
mutants. QSF adds explicit metastability assignments for 52 earlier
observed input/sync-stage names. No broad clock-group exception, no
constraint on unknown paths or DDR. Source-level R2 kit verified, new
actual Fit and independent CDC acceptance still required.

R2 Map on the connected Linux build PC stopped in two seconds, exit 3
(53 errors); no Fit or STA. Source recheck still passed. Actual Quartus
25.1 translates the deprecated `ADV_NETLIST_OPT_METASTABLE_REGS ON`
alias to `SYNCHRONIZATION_REGISTER_CHAIN_LENGTH ON` and rejects it:
the chain length must be an integer. All 52 illegal assignments are
independently matched to the exact R2 Map report.

R3 changes only QSF metadata assignments and package bookkeeping: use
the proven earlier AFSM R8 spelling `SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS"`
and `SYNCHRONIZATION_REGISTER_CHAIN_LENGTH 2` on the 26 exact first
stages, not both stages. Sprite RTL, target CDC SDC, ROM, Qsys, clocks,
pin assignments and Fit settings remain byte-identical. Package manifest
verified; actual R3 Map/Fit/STA yet to be measured. Inspect actual
endpoint/exception coverage and delay/skew reports before any timing
qualification, even if the next summary is green.

After an R3 Fit with exact identity, the additional coverage diagnostic
can report applied endpoint collections (28 controls/reset and nine
bundles), valid and ignored SDC exceptions, clock and SDC inventories,
max-skew, per-bundle setup/hold, and same-clock critical paths in all
four corners. The diagnostic uses the actual existing fitted database,
not a new build; its 131 report operations and endpoint completeness
are exercised with Tcl stubs. Quartus 25.1 Lite/Standard support for
each reporting option is checked by actual execution and failures are
retained; a missing or masked constraint is a blocker. This separates
tool completion, timing, coverage and physical/provider acceptance.

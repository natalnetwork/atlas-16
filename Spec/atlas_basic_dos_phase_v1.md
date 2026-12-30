# BASIC1PHASE — exclusive native BASIC workspace lifetime

The GFX2c test reproduced a real old DOS1f0 failure: a valid 251-line
BASIC source writes its seven-word line index across RAM2304–4095.
After BASIC succeeds the next real RUNGUI lookup reads 834 from
RAM3277 (previous DOS saved-bank busy flag) and fail-stops. Avoid
blindly clearing an apparent busy flag, which normally protects an
outstanding transaction. Instead establish the exclusive lifetime
**before** BASIC may overwrite the words. Two new isolated profiles
are provided: DOS1f0 + BASIC1PHASE (IR1), and GFX2c + BASIC1PHASE (IR2).
Original profiles, including DOS1f4b1, keep their exact images. The
latter must receive its own host-aware adaptation before integration.

## Native acquire and release

Only the real verified BASIC file loader's `SB_EXECUTE`, after safe
unpack and after the branch for Editor OPEN, acquires. Actual profile2,
shell6, operation4, mounted legacy result12, idle sector state2,
command/phase zero, device status1, TEXT mode and no active IRQ
(or the known timer-only context) are verified. No native mount/count,
file/handle/owner/capture ticket or competing busy gate may exist. The
combined capture variant additionally denies pending or valid receipts.
Unknown or pending state traps without sweeping any of it.

| RAM words | Meaning |
|---|---|
| 9926 | exclusive BASIC marker; 0 outside, 1 active/suspended |
| 9927–9929 | exact unsigned 16-bit high-water copies RAM3340,3546,3611 |
| 9930–9932 | independent complement consistency words |
| 9933 | bounded terminal sweep pointer |

No new use of external RAM. Exact predecessor pins plus assembly
numeric reference audit ensure no prior direct references to this
small scratch. Actual native runs witness the scope and indirect
accesses. Marker1 is written last **after** high-water copies and
complements. The original source and full 256-record BASIC index
remain at unchanged addresses; no per-line bank accesses. These
private records are not a mount grant and are not security against
arbitrary privileged raw RAM writes. On INPUT suspension and resume,
the marker and copies remain; state19 input dispatch rechecks marker,
legacy result and idle HAL, no DOS or GUI command routing. FS_STEP's
old read of overlapping F.STATE can only take the direct console path:
both possible values (1 and not 1) follow the same idle result12 and
command0. Actual long structured INPUT fixture reaches F.STATE=1 and
normal long INPUT reaches 0. New/active HAL requests, terminal FS
wait/command consumption and cold native service gates guard against
exclusive phase, rather than treating BASIC-index bits as authority.
Ordinary no-op sector waits and shell key poll preserve the fast path;
the overlapping-command and phase tests use a folded OR in the active
sector poll (zero only if both zero).

```mermaid
flowchart TD
 A["Verified BASIC load: services drained"] --> B["Save high-water, set phase1"]
 B --> C["BASIC index can overwrite 3200–3839"]
 C --> D["INPUT suspend/resume: phase remains1"]
 D --> E["Terminal status: validate saved state"]
 E --> F["Clear 640 words, restore 3 counters, phase0"]
```

Only actual terminal `SB_EXEC_RETURN` (not status12) can release.
Validate marker, terminal shell6/19, unchanged idle HAL, timer IRQ
context and all three complements before the sweep. Clear exactly
RAM3839 down to 3200 after proven exclusive ownership, no sector words
3840–4095 or legacy cache/text/source touched. Restore the exact three
unsigned counters (handle, file and real application owner) and then
clear copies, complement and pointer before marker0 last. Original
font restore, BASIC result/error and shell output follow. An invalid
backup or forged request traps without clearing unknown ownership;
no attempt to salvage prior checked directory or capture authority.

## Combined capture-only profile

The exact GFX2c predecessor now admits the same phase contract in IR2.
The native receipt capture and publication gates also refuse active
BASIC. All prior capture/commit guards retain their branch conditions.
For common ROM capacity, contiguous same-failure busy checks use an
OR (zero iff every word is zero), and only exact constant 0/1 compare
sequences in extra common gates become equivalent shorter instructions.
This preserves the original success D=0 and branch destinations. It
reclaims 58 common words; combined common 24,573 words (3 free). Keep
further cold code in overlay banks before combining DOS recheck or
repair; no implicit change of production profile. The actual GUI long
BASIC test confirms capture/close, long BASIC, next app, close/relaunch,
and a fresh checked Writer underlay. No repair consumer is enabled.

## Measured evidence

IR1 phase image `a45792bc5e9e6683eba81025a19f8f33d4e0b43c627fbdb9f58e1f3fd6403b82`,
HTML `b4156317feb387081eecf3e9623d4c875a4eeea27f88a8c923e9441eec8f1661`;
common 24,307 (+71), page1 7,198 (+577). Combined IR2 image
`850986c4c28849dd476b8951abaa3636e9cbd6c5efad99baf97b63f393e3b782`,
HTML `5c088eb89798ae12720c299df7a2bca27b321077ffaa134c1f83788def033748`;
page1 7,220, bank4 1,162, prior reserved pages trap. No changed default
IR1/IR2/DOS1f4b1 pins. Four actual long native BASIC commands (success,
structural error, INPUT resume, structured INPUT cancel) both profiles,
2,561 actual overlapped index stores, 2,560 known terminal clears, four
acquire/release pairs. Native owner high-water retained from real app;
iterator/file nonzero fixture counters 0xFFFE/0x8001 kept exact. On
next real RUNGUI owner increments rather than restarting. Exact cache,
font, immutable disk and screen/result in paired actual long BASIC:
2,031,989 → 2,047,832 guest retirements (+15,843, about 0.78%). Old next
LOOKUP traps; corrected next TYPE/MOUNT/RUNGUI succeeds. Ten actual
functional guard faults rejected; three compiling mutants rejected
(entry busy bypass, saved-counter integrity bypass, incomplete sweep).
Actual offline Chromium success, cancel, resumed input, next real GUI
and reset, no traffic/page errors.

| Actual native functional workload | Before | After |
|---|---:|---:|
| DOS1f0 Writer | 42,811,426 | 43,013,266 |
| DOS1f0 BASIC/Editor | 25,934,736 | 26,057,120 |
| GFX2c Writer | 42,857,755 | 43,053,854 |
| GFX2c BASIC/Editor | 25,934,749 | 26,055,563 |

Final guards add about 0.46–0.47% in these actual full workloads;
rejecting all active-phase service requests has a cost. Cold 640-word
sweep replaces unsafe reuse. No physical timing claim. Combined real
14 Writer paired frames still match both entire surfaces and 13 papers,
442 protected reads, all original blits/PRESENTs exact. Capture-only
intent remains, no claimed speedup.

Actual synchronous four-page CPU/store interpreter: 9 cases,
3,194,850 checks, 2,298,215 retirements; full IR2 combined 9 cases,
3,293,266 checks, 2,298,303 retirements. Both four terminal releases,
6 acquisitions (two deliberately fail on terminal corruption),
four actual timer IRQs, actual next native LOOKUP gate restored after
terminal. Fixture supplies trusted unpack context; actual browser/host
separate. Combined actual capture/PRESENT RTL 14 cases including
missing page, 490,599 checks, 25,483 retirements, 204 protected reads,
four receipts and four real IRQs. Exact fetch and bank selectors,
no external memory writes.

[Fixed evidence ledger](atlas_basic_dos_phase_cycles_v1.json).

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/base --dos-cleanup
python Tools/package_atlas_basic_dos_phase_candidate.py SDK32.zip FreeSans.ttf /tmp/phase
python Tools/package_atlas_writer_dirty_receipt_candidate.py SDK32.zip FreeSans.ttf /tmp/gfx
python Tools/package_atlas_gfx_basic_phase_candidate.py SDK32.zip FreeSans.ttf /tmp/combined
python Tools/test_atlas_basic_dos_phase_media.py /tmp/base/APPS32.IMG /tmp/media.img
node Software/simulator/test_basic_dos_phase.cjs /tmp/phase/candidate.html /tmp/phase/labels.json /tmp/media.img
node Software/simulator/test_basic_dos_phase.cjs /tmp/combined/candidate.html /tmp/combined/labels.json /tmp/media.img
node Software/simulator/test_basic_dos_phase_paired.cjs /tmp/base /tmp/phase /tmp/media.img
python Tools/test_atlas_basic_dos_phase_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_basic_dos_phase_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr --combined
python Tools/test_atlas_writer_dirty_receipt_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr --phase-isolation
python Tools/test_atlas_basic_dos_phase_mutations.py /tmp/phase /tmp/media.img
python Tools/test_atlas_basic_dos_phase_regressions.py /tmp/base/candidate.html /tmp/phase/candidate.html /tmp/gfx/candidate.html /tmp/combined/candidate.html /tmp/base/APPS32.IMG
python Software/simulator/test_basic_dos_phase_browser.py /tmp/phase/candidate.html /tmp/media.img --chromium /path/to/chromium
```

Next propagate this distinct phase contract across the explicitly
verified DOS1f4b1 lookup-recheck host lifecycle: check4/marker0 after
legacy file load must be revoked, not granted. Validate source and
host observation PCs, phase exit, long BASIC and actual owner/payload
before native query/file publication. No new SDK, reader grant,
persistent storage, repair consumer or physical FPGA result yet.

# R9 GP continuation policy

The isolated physical R9 trial observed exact held-profile flags
0x0006fb. The original one-shot GP observer explicitly rejects
any nonzero initial GPO or GPI, which is correct for fresh FPGA
configuration, but means it cannot perform a later live check
in the same configuration. It must not simply be called again:
a stale acknowledgement is not proof of ongoing clock liveness.

The separate experimental `atlas_hps_gp_epoch` layer retains
the same internal callback identity and request bit. It first
uses the unmodified fresh R9 protocol and accepts all three
samples only if they exactly match the measured reset-held
diagnostic profile. For every later observation it first
checks the exact previous GPO/GPI acknowledgement, then toggles
the request three times. Each callback is independently guarded;
an old acknowledgement may be polled only within the existing
100-poll bound, and a new response must have the correct signature,
request and unchanged 23-bit state, followed by a separated
identical sample and correct GPO readback. Any error or identity,
scope, status or liveness loss sticks; no retry, reinitialization
or additional hardware operation is attempted in that epoch.

This is deliberately **not** a general provider-ready state:
five file-quiescence flags are false in the physical profile,
while CPU/service reset are asserted. The `safe` callback must
be provided by an independently qualified manager/bridge owner
and enforce the independently expected scope before and after
each action. The continuation policy itself cannot open/close a
bridge, grant access, map a window, issue AXI, assert reset or
prove full drain. It has not been linked into any target boot
candidate.

## Verified

`Tools/test_atlas_gp_epoch.py`: 104 native x86 and emulated
Cortex-A9 fixture groups; paired output SHA-256
`1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857`.
47 continuation safety callbacks checked individually; all
23 new/absent status bits at first or continued observation
refused, delayed acknowledgement bounded and accepted when
correct, stale ACK, wrong context, unavailable callback, failed
effect and timeout denied. Six independently compiled weaknesses
rejected (sticky loss, wrong context, missing read guards,
no held-profile check, skipped prior ACK, changed profile).
The existing 61 fresh GP observer policy checks pass unchanged.
Only portable callback fixtures; no target read or effect.

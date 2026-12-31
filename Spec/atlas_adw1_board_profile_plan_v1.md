# Planned ADW1 board profile (not a qualified bitstream)

The current R8 evidence is for the prior AFSM profile only. Do not
reuse its fit/timing/CDC sign-off for the document profile.

## Exact identities and source-only component
- Exact native document ROM SHA-256:
  e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7.
- Exact Writer SHA-256:
  b9eb5798333e3605aa775866e546ec76a5bc91cdb3ed0bb5448cec801af7ab35.
- `atlas_native_doc_hps_service.sv` combines the three actual windows,
  actual CPU-retired document monitor, coherent HPS-local context and
  synchronized ADW1 CPU-side drain. Requires independent trusted
  loader, exclusive code protection, native owner and host privilege.
- AFSB and AFGE remain unchanged at their prior relative addresses;
  ADW1 proposal 0x40900 / 128 bytes was collision checked against the
  actual R8 four map views; no physical access is authorized by this.
- Keep existing default `file_candidate` hierarchy and prior ROM
  identity unchanged. New mutually exclusive document opt-in
  elaboration branch prevents accidental enable in prior release.
  No new GPIO or pin functions.

## Integration gates in order
1. Add separate document profile option to `atlas16_top`, only valid
   with the existing eight-page authenticated overlay/selector
   configuration. Own all three relative port bundles; disabled
   outputs zero. Preserve existing legacy hierarchy and default gates.
2. Connect independent native owner qualification from actual retired
   kernel state. Verify exact owner/version/page addresses against
   the actual linked ROM; service/echo scopes of the document path
   come only from the new document monitor. Writer executable memory
   must have exclusively CPU-local write access; inspect all possible
   write paths, and ensure the actual exact-code monitor invalidates
   on changes. Never tie an unknown code-protection signal high in a
   physical profile merely because the test fixture did.
3. Parameterize the separate loader/service authority for the exact
   new ROM digest, never allow a guest or raw HPS field to select it.
   Verify complete readback + fresh trusted edge while the CPU held.
   Ensure actual AFSM owner withdrawal and recovery hold until coherent
   AFSB, AFGE and both ADW1 drains; reset-generation proof retained
   and monotonic in the privileged driver. Observe CPU drain via
   the HPS 2FF output and separately review its metastability path.
4. Derive a separate Qsys source (no changes to the prior R8 package),
   add the 32-word ADW1 relative conduit and shared reset/clock to
   the exact proposed aperture, no enabled physical guest access.
   Inspect actual generated .sopcinfo, HDL/QIP and reset metadata;
   verify all prior apertures and HPS handoff again. Only then derive
   a separate board Map/Fit/STA/CDC package. Test actual tool output;
   no synthesis waivers or arbitrary timing exceptions.
5. Privileged HPS driver: ordered aligned full-width access,
   bounded waits, kernel-restricted mapping, no /dev/mem or general
   MMIO API, single owner lifetime, independent code identity/boot/
   reset-generation/owner proof and protected drain observations.
   Driver must hold the withdrawal gate during durable journal
   release. Reject uncertain GO/ACK; no write replay or automatic
   formatting. Actual board debug transport and UI remain separate.
6. Only after qualified hardware review and separately authorized
   user board test: temporary RAM-only/disposable regular-image
   exercise; successful native application save and fault tests,
   followed by controlled FAT32/USB read/write and persistence tests.
   No writing the original boot SD or raw block devices.

## DOS2bu source top route
The actual `atlas16_top` now has two mutually exclusive opt-in routes.
Default/document-off keeps the original `file_candidate` hierarchy and
PC parameters. Document-on requires exact eight-page overlay selector and
file service; unknown document option values or incompatible configuration
fail closed. New `file_document_candidate` alone exposes relative ADW1
and WNS1 capability; no legacy native service scope is connected to that
route. ROM digest qualification still requires fresh external proof and
complete readback; document code protection is an independent explicit
authority input. No physical shell enables it yet.

Seven actual top route cases and four compiling routing mutations
verified with Icarus using the temporary simulation-only equivalent
6-bit pure-store port alias (workaround for pre-existing compiler
assertion). The prior actual legacy full-top fixture also passes
271,798 checks with the same temporary alias. Production CPU source,
prior route hierarchy and R8 package bytes are unchanged.

## DOS2bv actual hardware code guard
A CPU-local RAM write filter now locks the exact Writer executable
word range 14752..16231 on the actual admitted retired document-gate
store (RAM[3526] = 10), before the native exact-code comparison.
Ordinary loading before the gate is unaffected. Any attempted retired
local code write while locked is blocked on that edge and latches
code fault; scope/owner authorization is revoked. Neither clearing
the guest gate word nor a partial CPU reset unlocks it. Explicit
independent owner withdrawal plus inactive actual grant and mailbox
(or coordinated reset) clears the lock. The monitor requires the
actual lock in addition to independently trusted ROM and host policy.
Only the document top selects this guard on the sole CPU-local RAM
write port; legacy routes are pass-through.

Actual synthetic full-top CPU attempted a code store after the gate:
old code word remained identical, readback unchanged and owner/grant
revoked (270,402 checks). Compiling mutant removing the actual RAM
write filter failed the precise readback assertion. The exact native
four-case RTL/C suite and three trust-denial cases still pass.

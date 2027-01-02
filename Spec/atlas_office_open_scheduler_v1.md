# AOL1: isolated typed ordinary OPEN scheduler handoff

Status: source-only unit and exact linked ROM branch test. Not deployed,
not a physical register allocation, and not yet the complete AOD2 file
chain. The AOD2 explicit cold grant and cold PC fixtures are not silently
removed or declared production-qualified.

## Contract

The new CPU-domain controller receives two independently qualified
observations: the exact post-rearm native context and the admitted
read-only grant (already selected by the trusted C dispatcher), plus a
coherently delivered offer with the same fields. It does not mint a grant
or turn a guest key into authorization. A future HPS crossing and
production owner/rearm/closure controller must independently establish
these signals. The 226-bit context preserves boot, generation, owner,
profile, GUI mode, app bank, OPEN/SAVE bit, serial and ticket; the
128-bit grant preserves lease, transport epoch and native version.

Only a matching OPEN in GUI mode (profile 1..3), exact owner and
current grant, rearmed prior result, free gate, closed result transport
and separately confirmed selected C job can be accepted. Serial,
ticket, lease, epoch and version highwater are spent at admission.
This first isolated controller permits repeated jobs of the same
boot/generation/owner/profile/mode with current bank; a changed owner
or domain needs coordinated reset. The CPU cannot write the status
word or trigger a grant. The candidate offset is private only.

The pinned ROM's ordinary scheduler reads a single read-only status
word. A value of 1 appears only on the exact pure retired read at the
fixed common address/page, outside IRQ. A stalled or wrong-address,
wrong-page, RMW or IRQ access returns 0 and cannot consume it. After
the successful read, the controller checks the two exact subsequent
retired branch PCs and pure first retirement at the exact cold entry.
The combinational entry permit covers that edge; the accepted pulse
and active lifetime are distinct signals. A future integration must
AND the native receiver's independently verified grant/scope with
this permit/accepted lifetime. The lifetime flag by itself is NOT a
storage or guest privilege grant. An absent offer/refused offer stays
on the ordinary native keyboard path. A loss, unexpected branch,
timeout or mismatched delivery fences the source unit and requests
independent revocation. A successful delivery must match the original
context/grant and show the inactive pair has become current. A
delivered result is not an end of grant: do not rearm until independent
withdrawal and joint drain, with gate free and result closed.
The native receiver retains its separate per-frame checks and operation
deadline; this unit bounds initial offer and branch wait only.

## Exact ROM source profile

AOL1 has source-only fixed SHA-256
`197eceb1003b8452b6b2e5448e1307e031898e050aa6039a44c617448ea17a4b`.
ADPH1 `8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02`
and previous old ROMs are unchanged. The four-word hook is
`@26345; D=M; @OPEN_LINK_ENTRY; D;JNE`; only the test allocation is
defined. KEY_POLL=1194, read retirement=1195, entry=22990. Three
semantically exact range-check compactions inside the existing cold
common gate save five words, so common ROM fits at 24,575 of 24,576,
with 67 original far gates and unchanged page sizes (page0 8,191 of
8,192). The old cold native RAM grant requirements are unchanged.
No new C pin, native request authority, physical map or timing proof is
created by this linked profile.

## Evidence

- 245 isolated checks, 23 independently compiling mutants rejected:
  rearm, closed result, selected job, context/grant, SAVE, read address,
  page, RMW, IRQ, five independent highwater/domain checks, branch,
  deadline, bank/delivery, drain and lifetime loss. Tests include
  two successful jobs without reset and direct unclaimed entry denial.
- Exhaustive 131,072 16-bit range-equivalence comparisons.
- Three actual synchronous CPU/overlay runs with exact readback of
  all 90,112 ROM words each: no offer (90,127 checks, 6 retirements),
  valid selected offer (90,127, 5), conflicting offer (90,128, 6).
  The valid offer executes the actual ROM branch from initial ordinary
  KEY_POLL and retires the first cold-gate instruction, not a forced
  cold entry PC. No offer and rejected offer resume actual KBD read.
  No native RAM write, AFSB request or file action in these tests.
- Initial ordinary scheduler state and independent admitted context
  remain explicit synthetic fixtures. The test deliberately stops on
  the entry retirement. No assertion of actual cold gate execution,
  new ROM receiver compatibility, app import, CDC, Quartus, or board
  qualification for AOL1.

Next: connect the one-shot offer to the actual guarded AOD dispatch
and post-rearm observations; qualify the exact linked receiver using
a dedicated read-only trusted grant instead of synthetic legacy grant
RAM fields. Revalidate C clients on the separately pinned image with
no arbitrary hash overrides; run all three full native paths, denial,
owner/lease loss, wrong offer and real drain/next job without a cold PC
fixture. Production board qualification and native SAVE are separate.

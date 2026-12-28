# Native pointer fit report gate

Goal: review the next returned Quartus native-pointer result before any programming. Extend the existing critical report audit with a distinct read-only profile. Keep diagnostic/full/wide modes unchanged.

- Test a synthetic result ZIP with 172 correct physical pins, matching native pointer revision, independently derived video/audio PLLs, forwarded video and audio clocks, complete nonnegative timing and same-build DDR summary.
- Reject missing/ambiguous clocks, wrong rates/masters/inversions, missing audio timing, stale revision, missing PLL QIPs, missing same-build DDR summary, duplicate/mixed reports and incorrect pins.
- Require manual CDC, PLL mode, memory packing, unconstrained paths, ignored assignments and real board acceptance; report never authorizes physical access.
- Run existing diagnostic/full/wide and text timing fixture tests as regressions. No RTL, Qsys, boot, MMIO, ROM or hardware changes.

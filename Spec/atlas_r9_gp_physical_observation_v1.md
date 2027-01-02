# R9 GP status-channel isolated physical observation

R9 Seed5 is the diagnostic fabric baseline, with the same 45 MHz
system clock and 74.242424 MHz independent pixel clock. On the
DE10-Nano, an approved single power-cycle trial loaded the exact
compressed FPP diagnostic image from the SD card. The 67 MiB boot
prefix was previously verified, then only the existing FAT and A2
partition region was updated; full bytewise readback after flush
matched the exact R9 image. The data-partition proposal was not
applied. The complete UART transcript is retained privately; the
[redacted technical observation](atlas_r9_gp_physical_observation_v1.json)
records its SHA-256 and independent parser results.

* U-Boot detected 1 GiB HPS DDR3, confirmed bridge resets 7 and
  DDR ports 0, and loaded the pinned isolated kernel/DTB.
* FPGA manager completed the compressed load with CONF_DONE at the
  first completion poll, DCLK and USER mode result 0, and two
  isolation/configuration guards. The resulting image witness was 1.
* GP channel returned three successful challenge responses with
  identical flags 0x0006fb. A total of 47 GP safe snapshots and
  165 raw bridge reset rows in the transcript were observed; the
  independent replay reports no issues.
* Decoded flags establish client hold/drain, disabled/quiescent guard,
  both overlay drains, both file-domain resets, ready pixel clock
  and no indicated protocol fault or request. Several file-domain
  quiescence flags remain false while the domains are held in reset;
  these must not be represented as a general quiescence proof.
* The pinned target Linux kernel identified MMC controller
  ff704000.dwmmc0, the SDXC card and its existing p1/p2 only.
  The observer-reported power cycle is distinct from independent
  forensic proof of electrical cold power (parser cold_power_proven
  remains false).

Independent replay: `python Tools/review_atlas_r9_gp_uart.py <private transcript>`.
GP isolated, first configuration and kernel isolation observations
all true, with an empty issue list. Neither isolation success nor
GP status is authority to open a bridge. The CPU and service are
still reset; no actual HPS provider admission, FPGA DDR traffic,
AtlasOS desktop, USB input or storage service qualification. Next
step is a bounded, reviewed transition with separately measured
continuity, reset, clocks, drains, rights and post-state, never a
blanket bridge enable. No automatic physical retry.

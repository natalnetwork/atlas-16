# Combined compact AtlasOS desktop acceptance

Exercise the exact current optional compact ROM (FreeSans supplied
locally, pointer, atomic cursor, BEEP, full native monitor incl PUTHEX)
through the existing actual Hack CPU / protected DDR / native 720p
fixture. Compare the full visible framebuffer, cursor tile, exact
pixel, keyboard guard and pointer event close. Verify retained native
monitor staging through actual guest input after returning to TEXT.
BEEP's 200ms timing is separately covered by the accelerated RTL
fixture; this acceptance does not simulate a full 200ms audio run.

No FPGA access, no license-sensitive generated font assets published;
this is simulation. Preserve original fixture's default ROM choices.

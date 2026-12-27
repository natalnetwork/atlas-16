# Atlas 16 – Gatterlabor

This educational code is deliberately separate from production FPGA source.
Use it with chapter 5 of [the German textbook](../hack_plus_lehrbuch.md).

## Run the structural versus real RTL comparison

From the repository root with Icarus Verilog installed:

```sh
iverilog -g2005-sv -s tb_nand_to_alu -o atlas-lab.vvp Hardware/hack_cpu.sv Doc/labs/nand_to_alu.sv Doc/labs/tb_nand_to_alu.sv
vvp atlas-lab.vvp
```

Expected: `PASS: 9238 complete truth/ALU/register comparisons`.
16 complete four-input truth tuples, 64 x 12 x 12 ALU control/operand
cases, six load/reset/hold register checks. The structural logic uses
explicit NAND primitives, while the actual `hack_alu` RTL uses word
operators. Both are simulated, not physically fitted. To study the
difference between register and combinational behaviour, try varying
the input before a rising edge. For a useful intentional failing test,
copy the lab file and change only the final NAND of `lab_xor` into AND;
compile the copy and confirm the truth test rejects it. Restore the
unmodified file afterwards.

No exercise accesses a physical board, interfaces or live DDR. The
SR-latch/master-slave diagrams in the book are functional teaching
models; the RTL uses real clocked-register semantics rather than
combinational feedback.

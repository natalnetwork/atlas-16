// Handler fragment only; existing tb_atlas_irq_top loads at PC 128.
// One-shot test: stop timer; clear device flag; ACK IRQ 2;
// set completion marker RAM[32]; return through hardware context.
@TMR_CTRL
M=0
@TMR_STATUS
M=1
@4
D=A
@IRQ_ACK
M=D
@32
M=1
@IRQ_RETURN
M=1

// One VBlank start event per raster frame, pixel -> system clock.
// A toggle is safe here because the next event is a whole frame away;
// it is not a generic high-rate event FIFO. Both resets derive from
// the shared board/mode reset, NOT the CPU-only loader reset.
module atlas_irq_vblank (
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,vblank_start,
    output logic irq_event
);
    logic toggle;
    (* async_reg = "true" *) logic sync1,sync2;
    logic prior;
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) toggle<=0;
        else if(vblank_start) toggle<=~toggle;
    end
    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin sync1<=0;sync2<=0;prior<=0;end
        else begin sync1<=toggle;sync2<=sync1;prior<=sync2;end
    end
    assign irq_event=!sys_rst&&(prior^sync2);
endmodule

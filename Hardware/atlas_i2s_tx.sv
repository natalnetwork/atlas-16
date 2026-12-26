// I2S master serializer, audio MCLK domain. For 12.288 MHz MCLK:
// BCLK = 3.072 MHz (MCLK/4), LRCLK = 48 kHz (BCLK/64).
// Signed 16-bit samples, 32-bit slots, left LRCLK low, MSB one
// bit AFTER LRCLK transition. Input samples must be in MCLK domain;
// a CDC mailbox and qualified PLL/HDMI I2C setup are separate gates.
module atlas_i2s_tx (
    input logic mclk,rst,
    input logic sample_valid,
    output logic sample_ready,
    input logic [15:0] sample_left,sample_right,
    output logic bclk,lrclk,sdata,
    output logic underrun_event
);
    logic div;
    logic [4:0] slot_pos;
    logic [15:0] left_q,right_q;
    wire falling=div&&bclk;
    // New immutable stereo pair at the transition to the left slot.
    assign sample_ready=!rst&&falling&&slot_pos==31&&lrclk;
    always_ff @(posedge mclk) begin
        if(rst) begin
            div<=0;bclk<=0;lrclk<=1;sdata<=0;
            slot_pos<=31;left_q<=0;right_q<=0;underrun_event<=0;
        end else begin
            underrun_event<=0;
            div<=~div;
            if(div)begin
                bclk<=~bclk;
                if(bclk)begin // falling edge: prepare next rising-edge bit
                    if(slot_pos==31)begin
                        slot_pos<=0;lrclk<=~lrclk;sdata<=0;
                        if(lrclk)begin
                            if(sample_valid)begin left_q<=sample_left;right_q<=sample_right;end
                            else begin left_q<=0;right_q<=0;underrun_event<=1;end
                        end
                    end else begin
                        slot_pos<=slot_pos+5'd1;
                        if(slot_pos<16)
                            sdata<=lrclk ? right_q[15-slot_pos] : left_q[15-slot_pos];
                        else sdata<=0;
                    end
                end
            end
        end
    end
endmodule

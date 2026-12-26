// Board-facing ADV7513 I2S digital transport. PLL generated independently
// in Quartus, target 12.288 MHz; this module never fabricates MCLK from a
// logic divider. The raw PLL lock and board reset asynchronously assert
// both bridge resets, with independent domain-local synchronous release.
// Even if the PLL clock stops, audio outputs are idle and the system side
// resets. Once clock resumes, audio gets full reset edges before use.
// MCLK is forwarded continuously, NOT gated by lock in FPGA fabric.
module atlas_hdmi_audio_link (
    input logic sys_clk,board_rst,pll_mclk,pll_locked,
    input logic [15:0] mix_left,mix_right,
    output logic hdmi_mclk,hdmi_sclk,hdmi_lrclk,hdmi_i2s0,
    output logic clock_ready,fault_event
);
    wire reset_async=board_rst||!pll_locked;
    (* async_reg="true" *) logic [1:0] sys_reset_pipe=2'b11,audio_reset_pipe=2'b11;
    always_ff @(posedge sys_clk or posedge reset_async)begin
        if(reset_async)sys_reset_pipe<=2'b11;
        else sys_reset_pipe<={sys_reset_pipe[0],1'b0};
    end
    always_ff @(posedge pll_mclk or posedge reset_async)begin
        if(reset_async)audio_reset_pipe<=2'b11;
        else audio_reset_pipe<={audio_reset_pipe[0],1'b0};
    end
    wire sys_rst=sys_reset_pipe[1];
    wire audio_rst=audio_reset_pipe[1];
    (* async_reg="true" *) logic [1:0] audio_ready_sync;
    always_ff @(posedge sys_clk or posedge reset_async)begin
        if(reset_async)audio_ready_sync<=0;
        else if(sys_rst)audio_ready_sync<=0;
        else audio_ready_sync<={audio_ready_sync[0],!audio_rst};
    end
    assign clock_ready=!sys_rst&&audio_ready_sync[1];
    // One event if a previously qualified link loses PLL lock. Board reset
    // deliberately does not report a fault. Serializer underrun crosses in
    // its own coherent event channel inside the bridge.
    // Assertion of the qualified-mode reset is asynchronous. Do not
    // wire that raw clock-ready fall into the core's interrupt/event net.
    // Sample through two system flops and issue a registered pulse.
    (* async_reg="true" *) logic [1:0] ready_history;
    logic ready_before,loss_event;
    always_ff @(posedge sys_clk or posedge board_rst)begin
        if(board_rst)begin ready_history<=0;ready_before<=0;loss_event<=0;end
        else begin
            ready_history<={ready_history[0],clock_ready};
            ready_before<=ready_history[1];
            loss_event<=ready_before&&!ready_history[1];
        end
    end
    wire transport_fault,bit_clock,word_clock,serial_data;
    atlas_hdmi_audio_bridge bridge(.sys_clk(sys_clk),.sys_rst(sys_rst),
        .mix_left(mix_left),.mix_right(mix_right),.audio_mclk(pll_mclk),.audio_rst(audio_rst),
        .i2s_bclk(bit_clock),.i2s_lrclk(word_clock),.i2s_data(serial_data),.transport_fault_event(transport_fault));
    assign fault_event=!board_rst&&(loss_event||(!sys_rst&&transport_fault));
    assign hdmi_mclk=pll_mclk;
    // Asynchronous fault can truncate the *failed* frame only. No gating
    // in normal operation; bad lock cannot leave stale data latched at pins.
    assign hdmi_sclk=audio_rst?1'b0:bit_clock;
    assign hdmi_lrclk=audio_rst?1'b1:word_clock;
    assign hdmi_i2s0=audio_rst?1'b0:serial_data;
endmodule

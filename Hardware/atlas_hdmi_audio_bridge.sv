// Logical sound transport to ADV7513 stereo I2S. External board
// wrapper must supply a qualified 12.288 MHz MCLK and shared reset
// on both domains (including PLL loss). Does NOT program HDMI I2C,
// create the audio PLL or claim sink/physical pin timing.
module atlas_hdmi_audio_bridge (
    input logic sys_clk,sys_rst,
    input logic [15:0] mix_left,mix_right,
    input logic audio_mclk,audio_rst,
    output logic i2s_bclk,i2s_lrclk,i2s_data,
    output logic transport_fault_event
);
    wire pair_ready,pair_valid;
    wire [15:0] pair_l,pair_r;
    wire underrun;
    atlas_audio_mailbox mailbox_inst(.sys_clk(sys_clk),.sys_rst(sys_rst),
        .mix_left(mix_left),.mix_right(mix_right),.audio_clk(audio_mclk),.audio_rst(audio_rst),
        .sample_valid(pair_valid),.sample_ready(pair_ready),.sample_left(pair_l),.sample_right(pair_r));
    atlas_i2s_tx tx(.mclk(audio_mclk),.rst(audio_rst),.sample_valid(pair_valid),
        .sample_ready(pair_ready),.sample_left(pair_l),.sample_right(pair_r),
        .bclk(i2s_bclk),.lrclk(i2s_lrclk),.sdata(i2s_data),.underrun_event(underrun));
    logic stream_started,fault_toggle;
    (* async_reg = "true" *) logic fault_sync1,fault_sync2;
    logic fault_prior;
    // The serializer sends silence while the CDC mailbox is priming.
    // Thereafter each missing sample pair is an audio underrun event.
    always_ff @(posedge audio_mclk)begin
        if(audio_rst)begin stream_started<=0;fault_toggle<=0;end
        else begin
            if(pair_ready&&pair_valid)stream_started<=1;
            if(underrun&&stream_started)fault_toggle<=~fault_toggle;
        end
    end
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin fault_sync1<=0;fault_sync2<=0;fault_prior<=0;end
        else begin fault_sync1<=fault_toggle;fault_sync2<=fault_sync1;fault_prior<=fault_sync2;end
    end
    assign transport_fault_event=!sys_rst&&(fault_sync2^fault_prior);
endmodule

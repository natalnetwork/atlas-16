// Coherent snapshot of a 16-bit stereo mix across sys->MCLK domains.
// Audio side requests new pair only after consumption. Held source
// bundle is immutable until subsequent request; destination waits
// for synchronized acknowledgement before capture. Shared reset in
// both domains is required, e.g. board reset or loss of audio PLL lock.
module atlas_audio_mailbox (
    input logic sys_clk,sys_rst,
    input logic [15:0] mix_left,mix_right,
    input logic audio_clk,audio_rst,
    output logic sample_valid,
    input logic sample_ready,
    output logic [15:0] sample_left,sample_right
);
    logic request,ack,awaiting;
    (* async_reg = "true" *) logic req1,req2,ack1,ack2;
    logic [31:0] held;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin req1<=0;req2<=0;ack<=0;held<=0;end
        else begin
            req1<=request;req2<=req1;
            if(req2!=ack)begin held<={mix_left,mix_right};ack<=req2;end
        end
    end
    always_ff @(posedge audio_clk)begin
        if(audio_rst)begin
            ack1<=0;ack2<=0;request<=0;awaiting<=0;
            sample_valid<=0;sample_left<=0;sample_right<=0;
        end else begin
            ack1<=ack;ack2<=ack1;
            if(sample_valid)begin
                if(sample_ready)sample_valid<=0;
            end else if(!awaiting)begin
                request<=~request;awaiting<=1;
            end else if(ack2==request)begin
                {sample_left,sample_right}<=held;sample_valid<=1;awaiting<=0;
            end
        end
    end
endmodule

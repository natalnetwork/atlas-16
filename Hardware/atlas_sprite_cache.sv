// Two-bank frame tile cache: sys writes reserved bank; pixel reads
// only published current-frame bank. No simultaneous ownership.
// Metadata bundled with request toggle, held until synchronized ack.
// One synchronous pixel read port per tile in each bank; actual
// Cyclone V RAM packing and CDC/IO timing remain synthesis gates.
module atlas_sprite_cache #(parameter integer WIDE_720=0, X_BITS=9+WIDE_720, Y_BITS=8+WIDE_720) (
    input logic sys_clk,sys_rst,
    output logic stage_ready,
    input logic stage_start,stage_abort,stage_commit,stage_we,
    input logic [3:0] stage_sprite,
    input logic [6:0] stage_index,
    input logic [15:0] stage_data,publish_frame,publish_present,
    input logic [16*X_BITS-1:0] publish_xs,
    input logic [16*Y_BITS-1:0] publish_ys,
    input logic [16*8-1:0] publish_keys,
    input logic [16*4-1:0] publish_flags,
    output logic cache_fault,
    input logic pixel_clk,pixel_rst,frame_start,
    input logic [15:0] frame_id,
    input logic color_mode,
    output logic active_valid,
    output logic [15:0] active_frame,active_present,
    output logic [16*X_BITS-1:0] active_xs,
    output logic [16*Y_BITS-1:0] active_ys,
    output logic [16*8-1:0] active_keys,
    output logic [16*4-1:0] active_flags,
    input logic read_enable,
    input logic [15:0] read_frame,
    input logic [9:0] read_x,read_y,
    input logic [16*7-1:0] read_indices,
    output logic read_valid,
    output logic [15:0] result_frame,
    output logic [9:0] result_x,result_y,
    output wire [16*16-1:0] read_words
);
    logic [1:0] req_toggle,ack_toggle;
    (* async_reg = "true" *) logic [1:0] ack1,ack2,req1,req2;
    logic filling,fill_bank,active_bank;
    logic [15:0] frame_q[0:1],present_q[0:1];
    logic [16*X_BITS-1:0] xs_q[0:1];
    logic [16*Y_BITS-1:0] ys_q[0:1];
    logic [16*8-1:0] keys_q[0:1];
    logic [16*4-1:0] flags_q[0:1];
    // The producer metadata is immutable while req!=ack. Capture it
    // into pixel-domain registers after the two-flop request crossing.
    // The frame comparator and large active metadata mux then operate
    // exclusively on pixel-clock values, not a cross-clock comparison.
    logic [1:0] captured_valid;
    logic [15:0] captured_frame[0:1],captured_present[0:1];
    logic [16*X_BITS-1:0] captured_xs[0:1];
    logic [16*Y_BITS-1:0] captured_ys[0:1];
    logic [16*8-1:0] captured_keys[0:1];
    logic [16*4-1:0] captured_flags[0:1];
    wire free0=req_toggle[0]==ack2[0],free1=req_toggle[1]==ack2[1];
    assign stage_ready=!sys_rst&&!cache_fault&&!filling&&(free0||free1);
    wire invalid_stage=(stage_start&&!stage_ready)||
        ((stage_we||stage_commit||stage_abort)&&!filling)||
        (stage_we&&(stage_commit||stage_abort))||(stage_commit&&stage_abort);
    wire write_allowed=!sys_rst&&!cache_fault&&!invalid_stage&&filling&&stage_we;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            req_toggle<=0;ack1<=0;ack2<=0;filling<=0;fill_bank<=0;cache_fault<=0;
            for(integer k=0;k<2;k=k+1)begin
                frame_q[k]<=0;present_q[k]<=0;xs_q[k]<=0;ys_q[k]<=0;keys_q[k]<=0;flags_q[k]<=0;
            end
        end else begin
            ack1<=ack_toggle;ack2<=ack1;
            if(invalid_stage)cache_fault<=1;
            else if(!cache_fault)begin
                if(stage_start)begin filling<=1;fill_bank<=!free0;end
                if(stage_abort)filling<=0;
                if(stage_commit)begin
                    frame_q[fill_bank]<=publish_frame;present_q[fill_bank]<=publish_present;
                    xs_q[fill_bank]<=publish_xs;ys_q[fill_bank]<=publish_ys;
                    keys_q[fill_bank]<=publish_keys;flags_q[fill_bank]<=publish_flags;
                    req_toggle[fill_bank]<=~req_toggle[fill_bank];filling<=0;
                end
            end
        end
    end
    wire pending0=req2[0]!=ack_toggle[0],pending1=req2[1]!=ack_toggle[1];
    wire match0=pending0&&captured_valid[0]&&captured_frame[0]==frame_id&&color_mode;
    wire match1=pending1&&captured_valid[1]&&captured_frame[1]==frame_id&&color_mode;
    wire capture_pending=(pending0&&!captured_valid[0])||(pending1&&!captured_valid[1]);
    wire read_allowed=!pixel_rst&&!frame_start&&active_valid&&color_mode&&active_frame==frame_id&&
                      read_enable&&read_frame==active_frame;
    task automatic accept_bank(input logic b);
        begin
            active_bank<=b;active_valid<=1;active_frame<=captured_frame[b];active_present<=captured_present[b];
            active_xs<=captured_xs[b];active_ys<=captured_ys[b];active_keys<=captured_keys[b];active_flags<=captured_flags[b];
        end
    endtask
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            req1<=0;req2<=0;ack_toggle<=0;active_valid<=0;active_bank<=0;
            active_frame<=0;active_present<=0;active_xs<=0;active_ys<=0;active_keys<=0;active_flags<=0;
            read_valid<=0;result_frame<=0;result_x<=0;result_y<=0;
            captured_valid<=0;
            // Values are never used until capture_valid. Do not create a
            // wide asynchronous reset fanout for the metadata bank.
        end else begin
            req1<=req_toggle;req2<=req1;
            for(integer k=0;k<2;k=k+1)begin
                if(req2[k]==ack_toggle[k])captured_valid[k]<=0;
                else if(!captured_valid[k])begin
                    captured_frame[k]<=frame_q[k];captured_present[k]<=present_q[k];
                    captured_xs[k]<=xs_q[k];captured_ys[k]<=ys_q[k];
                    captured_keys[k]<=keys_q[k];captured_flags[k]<=flags_q[k];
                    captured_valid[k]<=1;
                end
            end
            read_valid<=read_allowed;
            if(read_allowed)begin result_frame<=read_frame;result_x<=read_x;result_y<=read_y;end
            if(frame_start||(active_valid&&(active_frame!=frame_id||!color_mode)))begin
                if(active_valid)ack_toggle[active_bank]<=req2[active_bank];
                active_valid<=0;active_present<=0;
            end else if(active_valid)begin
                // First matching bank remains selected for this frame.
                // Other publications (duplicates or stale) return ownership.
                if(active_bank==0&&pending1)ack_toggle[1]<=req2[1];
                if(active_bank==1&&pending0)ack_toggle[0]<=req2[0];
            end else if(!capture_pending)begin
                // Wait for every currently pending bank to be captured,
                // preserving deterministic bank0 priority and ownership.
                if(match0)begin
                    accept_bank(0);
                    if(pending1)ack_toggle[1]<=req2[1];
                end else if(match1)begin
                    accept_bank(1);
                    if(pending0)ack_toggle[0]<=req2[0];
                end else begin
                    if(pending0)ack_toggle[0]<=req2[0];
                    if(pending1)ack_toggle[1]<=req2[1];
                end
            end
        end
    end
    wire [255:0] bank_words[0:1];
    genvar b, s;
    generate for(b=0;b<2;b=b+1)begin : bank_mem
        for(s=0;s<16;s=s+1)begin : tile
            (* ramstyle = "M10K" *) logic [15:0] mem[0:127];
            logic [15:0] read_q;
            always_ff @(posedge sys_clk)
                if(write_allowed&&fill_bank==1'(b)&&stage_sprite==4'(s))mem[stage_index]<=stage_data;
            always_ff @(posedge pixel_clk)
                if(read_allowed&&active_bank==1'(b))read_q<=mem[read_indices[s*7+:7]];
            assign bank_words[b][s*16+:16]=read_q;
        end
    end endgenerate
    assign read_words=read_valid&&active_valid ? bank_words[active_bank] : 256'd0;
endmodule

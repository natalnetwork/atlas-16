// System-domain Q16 tile fetcher. Reserve staging bank before start;
// publish immutable complete frame snapshot with per-tile validity.
// The pixel-domain cache/ownership bridge is a separate block.
module atlas_sprite_tile_loader #(parameter integer WIDE_720=0, X_BITS=9+WIDE_720, Y_BITS=8+WIDE_720) (
    input logic clk,rst,
    input logic frame_valid,
    output logic frame_ready,
    input logic [15:0] frame_id,
    input logic frame_color,frame_error,
    input logic [16*27-1:0] tile_bases,
    input logic [16*X_BITS-1:0] sprite_xs,
    input logic [16*Y_BITS-1:0] sprite_ys,
    input logic [16*8-1:0] sprite_keys,
    input logic [16*4-1:0] sprite_flags,
    input logic stage_ready,
    output logic stage_start,stage_abort,stage_commit,stage_we,
    output logic [3:0] stage_sprite,
    output logic [6:0] stage_index,
    output logic [15:0] stage_data,
    output logic publish_valid,
    input logic publish_ready,
    output logic [15:0] publish_frame,publish_present,publish_errors,
    output logic [16*X_BITS-1:0] publish_xs,
    output logic [16*Y_BITS-1:0] publish_ys,
    output logic [16*8-1:0] publish_keys,
    output logic [16*4-1:0] publish_flags,
    output logic busy,protocol_fault,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error,mem_rsp_last
);
    typedef enum logic [2:0] {IDLE,SCAN,SEND,WAIT_RSP,ADVANCE,PUBLISH,ABORT} state_t;
    state_t state;
    logic [16*27-1:0] bases;
    logic [3:0] sprite;
    logic [6:0] word_index;
    logic [4:0] chunk_left;
    logic cancelled;
    wire [26:0] base=bases[sprite*27+:27];
    wire [27:0] last_word={1'b0,base}+28'd127;
    wire tile_active=publish_flags[sprite*4];
    wire cancel_now=frame_valid&&frame_id!=publish_frame&&state!=IDLE&&state!=PUBLISH&&state!=ABORT;
    wire malformed=mem_rsp_valid&&(mem_rsp_error ? !mem_rsp_last : mem_rsp_last!=(chunk_left==1));
    assign frame_ready=!rst&&!protocol_fault&&state==IDLE&&stage_ready;
    assign stage_start=frame_valid&&frame_ready;
    assign stage_abort=!rst&&state==ABORT;
    assign publish_valid=!rst&&state==PUBLISH;
    assign stage_commit=publish_valid&&publish_ready;
    assign busy=!rst&&state!=IDLE;
    assign mem_req_valid=!rst&&state==SEND;
    assign mem_req_len=6'd16;
    assign mem_rsp_ready=!rst&&state==WAIT_RSP;
    assign stage_we=mem_rsp_ready&&mem_rsp_valid&&!cancelled&&!cancel_now&&!malformed&&!mem_rsp_error;
    assign stage_sprite=sprite;
    assign stage_index=word_index;
    assign stage_data=stage_we ? mem_rsp_data : 16'd0;
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;bases<=0;publish_frame<=0;publish_present<=0;publish_errors<=0;
            publish_xs<=0;publish_ys<=0;publish_keys<=0;publish_flags<=0;
            sprite<=0;word_index<=0;chunk_left<=0;mem_req_addr<=0;cancelled<=0;protocol_fault<=0;
        end else begin
            case(state)
                IDLE:if(stage_start)begin
                    bases<=tile_bases;publish_frame<=frame_id;publish_present<=0;publish_errors<=0;
                    publish_xs<=sprite_xs;publish_ys<=sprite_ys;publish_keys<=sprite_keys;publish_flags<=sprite_flags;
                    sprite<=0;cancelled<=0;
                    state<=frame_color&&!frame_error ? SCAN : PUBLISH;
                end
                SCAN:begin
                    if(cancel_now)state<=ABORT;
                    else if(!tile_active)state<=ADVANCE;
                    else if(last_word[27:26]!=0)begin publish_errors[sprite]<=1;state<=ADVANCE;end
                    else begin word_index<=0;chunk_left<=16;mem_req_addr<=base[25:0];state<=SEND;end
                end
                SEND:begin
                    if(cancel_now)cancelled<=1;
                    // Never withdraw or alter an already offered burst.
                    if(mem_req_valid&&mem_req_ready)state<=WAIT_RSP;
                end
                WAIT_RSP:begin
                    if(cancel_now)cancelled<=1;
                    if(mem_rsp_valid&&mem_rsp_ready)begin
                        if(cancelled||cancel_now)begin
                            if(mem_rsp_last)state<=ABORT;
                        end else if(malformed)begin
                            protocol_fault<=1;cancelled<=1;
                            if(mem_rsp_last)state<=ABORT;
                        end else if(mem_rsp_error)begin
                            publish_errors[sprite]<=1;state<=ADVANCE;
                        end else if(mem_rsp_last)begin
                            if(word_index==127)begin
                                publish_present[sprite]<=1;state<=ADVANCE;
                            end else begin
                                word_index<=word_index+7'd1;mem_req_addr<=mem_req_addr+26'd16;
                                chunk_left<=16;state<=SEND;
                            end
                        end else begin
                            word_index<=word_index+7'd1;chunk_left<=chunk_left-5'd1;
                        end
                    end
                end
                ADVANCE:begin
                    if(cancel_now)state<=ABORT;
                    else if(sprite==15)state<=PUBLISH;
                    else begin sprite<=sprite+4'd1;state<=SCAN;end
                end
                PUBLISH:if(stage_commit)state<=IDLE;
                ABORT:state<=IDLE;
                default:begin protocol_fault<=1;state<=ABORT;end
            endcase
        end
    end
endmodule

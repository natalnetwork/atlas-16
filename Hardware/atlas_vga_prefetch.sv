// System-domain read-only scanline prefetcher. One logical memory transaction
// outstanding. A frame descriptor is accepted even during an old transaction;
// cancel partial slot immediately and drain offered request/response before
// starting any new frame. No rollback of completed lines (pixel tags discard).
// Memory error aborts current frame, next descriptor may recover. Transport
// overrun is fatal until shared board reset. No real-time/bandwidth guarantee.
module atlas_vga_prefetch (
    input logic clk,rst,
    input logic frame_valid,
    output logic frame_ready,
    input logic [43:0] frame_descriptor,
    input logic frame_overrun,
    input logic progress_valid,
    input logic [15:0] progress_frame,
    input logic [8:0] progress_floor,
    output logic busy,frame_error,fault,

    output logic [1:0] slot_start,
    input logic [1:0] slot_start_ready,
    output logic [51:0] slot_base,
    output logic [31:0] slot_frame,
    output logic [15:0] slot_y,
    output logic [1:0] slot_color,
    input logic [1:0] slot_fill_error,
    output logic [1:0] slot_put_valid,
    input logic [1:0] slot_put_ready,
    output logic [31:0] slot_put_data,
    output logic [1:0] slot_abort,

    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error
);
    typedef enum logic [1:0] {IDLE,SEND,WAIT_RSP,PUT} state_t;
    state_t state;
    logic frame_active,mode,slot,cancelled;
    logic [15:0] epoch,held_data;
    logic [25:0] base,address;
    logic [7:0] row,word_index;
    wire descriptor_mode=frame_descriptor[27];
    wire [25:0] descriptor_base=frame_descriptor[26:1];
    wire [26:0] descriptor_last={1'b0,descriptor_base}+(descriptor_mode?27'd65535:27'd8191);
    wire descriptor_error=frame_descriptor[0] || descriptor_last[26];
    wire new_frame=frame_valid && frame_ready;
    wire slot_failed=state!=IDLE && !cancelled && slot_fill_error[slot];
    // Recovery intentionally jumps ahead by two rows after a missed line.
    // A full slow 8bpp fill can take longer than one raster row: restarting
    // always at the already-visible row can livelock under sustained load.
    // This is a best-effort policy, not a physical timing guarantee.
    wire floor_matches=progress_valid && progress_frame==epoch;
    wire stale_line=frame_active && floor_matches && progress_floor>{1'b0,row};
    wire new_floor_matches=progress_valid && progress_frame==frame_descriptor[43:28];
    wire [8:0] recovery_row=progress_floor>=9'd254 ? 9'd255 : progress_floor+9'd2;
    wire cancel_now=new_frame || frame_overrun || fault || slot_failed || stale_line;
    wire response_error=state==WAIT_RSP && mem_rsp_valid && mem_rsp_error && !cancelled && !cancel_now;
    wire [15:0] row_offset=mode?{row,8'b0}:{3'b0,row,5'b0};
    wire [25:0] next_base=base+{10'b0,row_offset};
    wire choose_slot=!slot_start_ready[0];
    wire start_line=!rst && state==IDLE && frame_active && !cancel_now && (|slot_start_ready);
    wire put_word=!rst && state==PUT && !cancelled && !cancel_now;
    wire abort_line=!rst && state!=IDLE && !cancelled && (cancel_now || response_error);

    assign frame_ready=!rst;
    assign busy=!rst && (frame_active || state!=IDLE);
    assign slot_start=start_line?(choose_slot?2'b10:2'b01):2'b00;
    assign slot_base={next_base,next_base};
    assign slot_frame={epoch,epoch};
    assign slot_y={row,row};
    assign slot_color={mode,mode};
    assign slot_put_valid=put_word?(slot?2'b10:2'b01):2'b00;
    assign slot_put_data={held_data,held_data};
    assign slot_abort=abort_line?(slot?2'b10:2'b01):2'b00;
    // Cancellation must never retract an already offered request.
    assign mem_req_valid=!rst && state==SEND;
    assign mem_req_addr=address;
    assign mem_rsp_ready=!rst && state==WAIT_RSP;

    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE; frame_active<=0; mode<=0; slot<=0; cancelled<=0;
            epoch<=0; base<=0; row<=0; word_index<=0; address<=0; held_data<=0;
            frame_error<=0; fault<=0;
        end else begin
            if(new_frame) begin
                epoch<=frame_descriptor[43:28]; mode<=descriptor_mode; base<=descriptor_base;
                row<=(new_floor_matches && progress_floor!=0)?recovery_row[7:0]:8'b0;
                frame_error<=descriptor_error;
                frame_active<=!descriptor_error && !frame_overrun && !fault &&
                              !(new_floor_matches && progress_floor>=9'd256);
            end else if(stale_line) begin
                // If still draining and raster catches our recovery target,
                // update it again. Never reassign the old address/response.
                row<=recovery_row[7:0];
                if(progress_floor>=9'd256) frame_active<=0;
            end
            if(frame_overrun) begin fault<=1; frame_active<=0; end
            if(slot_failed && !new_frame) begin frame_error<=1; frame_active<=0; end
            if(abort_line) cancelled<=1;

            case(state)
                IDLE: if(start_line) begin
                    slot<=choose_slot; address<=next_base; word_index<=0;
                    cancelled<=0; state<=SEND;
                end
                SEND: if(mem_req_ready) state<=WAIT_RSP;
                WAIT_RSP: if(mem_rsp_valid) begin
                    if(cancelled || cancel_now) state<=IDLE;
                    else if(mem_rsp_error) begin
                        frame_error<=1; frame_active<=0; state<=IDLE;
                    end else begin held_data<=mem_rsp_data; state<=PUT; end
                end
                PUT: if(cancelled || cancel_now) state<=IDLE;
                    else if(slot_put_ready[slot]) begin
                        if(word_index==(mode?8'd255:8'd31)) begin
                            state<=IDLE;
                            if(row==8'hff) frame_active<=0;
                            else row<=row+1'b1;
                        end else begin
                            address<=address+1'b1; word_index<=word_index+1'b1; state<=SEND;
                        end
                    end
                default: state<=IDLE;
            endcase
        end
    end
endmodule

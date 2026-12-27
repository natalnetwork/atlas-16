// Burst-capable system prefetcher. Read commands use actual word count
// 1..BURST_WORDS (<=32); never cross a line. Confirmed stream beats
// transfer directly to the owned slot via ready/valid backpressure.
// Frame/stale/fault cancellation aborts only partial line, holds already
// offered command, drains every subsequent beat until terminal Last.
// Invalid/error never publishes partial data; shared board reset only.
// No physical SDRAM timing or deadline assertion.
module atlas_vga_burst_prefetch #(parameter integer BURST_WORDS=32, WIDE_720=0, ROW_BITS=8+WIDE_720, NATIVE_LINE_ALIGN=0) (
    input logic clk,rst,
    input logic frame_valid,
    output logic frame_ready,
    input logic [43:0] frame_descriptor,
    input logic frame_overrun,
    input logic progress_valid,
    input logic [15:0] progress_frame,
    input logic [8:0] progress_floor,
    input logic bus_protocol_fault,
    output logic busy,frame_error,fault,

    output logic [1:0] slot_start,
    input logic [1:0] slot_start_ready,
    output logic [51:0] slot_base,
    output logic [31:0] slot_frame,
    output logic [2*ROW_BITS-1:0] slot_y,
    output logic [1:0] slot_color,
    input logic [1:0] slot_fill_error,
    output logic [1:0] slot_put_valid,
    input logic [1:0] slot_put_ready,
    output logic [31:0] slot_put_data,
    output logic [1:0] slot_abort,

    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error,mem_rsp_last
);
    typedef enum logic [1:0] {IDLE,SEND,STREAM} state_t;
    state_t state;
    logic frame_active,mode,slot,cancelled;
    logic [15:0] epoch;
    logic [25:0] base,address;
    logic [ROW_BITS-1:0] row;
    logic [8:0] line_left;
    logic [5:0] chunk_len,chunk_left;
    localparam [5:0] QUANTUM=BURST_WORDS;
    function automatic [5:0] chunk(input [8:0] n);
        chunk=n>{3'b0,QUANTUM}?QUANTUM:n[5:0];
    endfunction
    wire descriptor_mode=frame_descriptor[27];
    wire [25:0] descriptor_base=frame_descriptor[26:1];
    wire [26:0] descriptor_last={1'b0,descriptor_base}+(descriptor_mode?(WIDE_720?27'd172799:27'd65535):27'd8191);
    wire descriptor_error=frame_descriptor[0] || descriptor_last[26];
    wire new_frame=frame_valid && frame_ready;
    wire slot_failed=state!=IDLE && !cancelled && slot_fill_error[slot];
    wire floor_matches=progress_valid && progress_frame==epoch;
    wire stale_line=frame_active && floor_matches && progress_floor>9'(row);
    wire new_floor_matches=progress_valid && progress_frame==frame_descriptor[43:28];
    wire [8:0] last_row=WIDE_720&&mode?9'd479:9'd255;
    wire [8:0] descriptor_last_row=WIDE_720&&descriptor_mode?9'd479:9'd255;
    wire [8:0] recovery_row=progress_floor>=last_row-1 ? last_row : progress_floor+9'd2;
    wire [8:0] new_recovery_row=progress_floor>=descriptor_last_row-1 ? descriptor_last_row : progress_floor+9'd2;
    wire cancel_now=new_frame || frame_overrun || bus_protocol_fault || fault || slot_failed || stale_line;
    wire malformed=mem_rsp_valid && (chunk_left==0 ||
                         (mem_rsp_error?!mem_rsp_last:(mem_rsp_last!=(chunk_left==1))));
    wire bad_beat=state==STREAM && mem_rsp_valid && (malformed || mem_rsp_error);
    wire [17:0] wide_y=18'(row);
    wire [17:0] row_offset=mode?(WIDE_720?((wide_y<<8)+(wide_y<<6)+(wide_y<<5)+(wide_y<<3)):(wide_y<<8)):(wide_y<<5);
    wire [25:0] next_base=base+26'(row_offset);
    wire [8:0] new_line_words=mode?(WIDE_720?9'd360:9'd256):9'd32;
    // Optional Q32/256-bit DDR path: end the first burst of each row at
    // a native 16-word boundary. All subsequent full quanta are aligned.
    // Default and other quantum sizes retain the original chunks.
    localparam ALIGN_Q32=NATIVE_LINE_ALIGN && BURST_WORDS==32;
    wire [5:0] first_limit=ALIGN_Q32?6'd32-{2'b0,next_base[3:0]}:QUANTUM;
    wire [5:0] first_len=new_line_words>{3'b0,first_limit}?first_limit:new_line_words[5:0];
    wire choose_slot=!slot_start_ready[0];
    wire start_line=!rst && state==IDLE && frame_active && !cancel_now && (|slot_start_ready);
    wire put_word=!rst && state==STREAM && mem_rsp_valid && !cancelled && !cancel_now && !bad_beat;
    wire abort_line=!rst && state!=IDLE && !cancelled && (cancel_now || bad_beat);

    assign frame_ready=!rst;
    assign busy=!rst && (frame_active || state!=IDLE);
    assign slot_start=start_line?(choose_slot?2'b10:2'b01):2'b00;
    assign slot_base={next_base,next_base};
    assign slot_frame={epoch,epoch};
    assign slot_y={row,row};
    assign slot_color={mode,mode};
    assign slot_put_valid=put_word?(slot?2'b10:2'b01):2'b00;
    assign slot_put_data=put_word?{mem_rsp_data,mem_rsp_data}:32'b0;
    assign slot_abort=abort_line?(slot?2'b10:2'b01):2'b00;
    // Hold offered command even after cancellation; arbiter owns until Last.
    assign mem_req_valid=!rst && state==SEND;
    assign mem_req_addr=address;
    assign mem_req_len=chunk_len;
    assign mem_rsp_ready=!rst && state==STREAM &&
                         (cancelled || cancel_now || bad_beat || slot_put_ready[slot]);

    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE; frame_active<=0; mode<=0; slot<=0; cancelled<=0;
            epoch<=0; base<=0; row<=0; address<=0;
            line_left<=0; chunk_len<=0; chunk_left<=0;
            frame_error<=0; fault<=0;
        end else begin
            if(new_frame) begin
                epoch<=frame_descriptor[43:28]; mode<=descriptor_mode; base<=descriptor_base;
                row<=(new_floor_matches && progress_floor!=0)?ROW_BITS'(new_recovery_row):'0;
                frame_error<=descriptor_error;
                frame_active<=!descriptor_error && !frame_overrun && !bus_protocol_fault && !fault &&
                              !(new_floor_matches && progress_floor>descriptor_last_row);
            end else if(stale_line) begin
                row<=ROW_BITS'(recovery_row);
                if(progress_floor>last_row) frame_active<=0;
            end
            if(frame_overrun || bus_protocol_fault) begin fault<=1; frame_active<=0; end
            if(slot_failed && !new_frame) begin frame_error<=1; frame_active<=0; end
            if(abort_line) cancelled<=1;

            case(state)
                IDLE: if(start_line) begin
                    slot<=choose_slot; address<=next_base;
                    line_left<=new_line_words; chunk_len<=first_len;
                    chunk_left<=first_len; cancelled<=0; state<=SEND;
                end
                SEND: if(mem_req_ready) state<=STREAM;
                STREAM: if(mem_rsp_valid && mem_rsp_ready) begin
                    if(chunk_left!=0) chunk_left<=chunk_left-1'b1;
                    if(malformed) begin
                        // Malformed response itself violates framing. Drain
                        // if backend continues, cease all new work until reset.
                        fault<=1; frame_active<=0; cancelled<=1;
                        if(mem_rsp_last) state<=IDLE;
                    end else if(cancelled || cancel_now) begin
                        if(mem_rsp_last) state<=IDLE;
                    end else if(mem_rsp_error) begin
                        frame_error<=1; frame_active<=0; state<=IDLE;
                    end else begin // exactly one successful slot Put
                        line_left<=line_left-1'b1;
                        if(mem_rsp_last) begin
                            if(line_left==1) begin
                                state<=IDLE;
                                if(9'(row)==last_row) frame_active<=0;
                                else row<=row+1'b1;
                            end else begin
                                address<=address+{20'b0,chunk_len};
                                chunk_len<=chunk(line_left-1'b1);
                                chunk_left<=chunk(line_left-1'b1);
                                state<=SEND;
                            end
                        end
                    end
                end
                default: begin state<=IDLE; fault<=1; frame_active<=0; end
            endcase
        end
    end
endmodule

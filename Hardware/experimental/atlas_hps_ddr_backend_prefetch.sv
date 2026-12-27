// M3p2 experimental two-line read FIFO for the 256-bit HPS port.
// Not selected by either issued board project. Exactly one logical
// transaction and at most one accepted native read awaiting its response.
// A pending read reserves one of the two FIFO slots. Native burstcount=1.
// The peer reset is shared; do not reset this module independently while
// commands are outstanding. Revocation must drain the accepted transaction.
module atlas_hps_ddr_backend_prefetch(
    input logic clk,rst,
    input logic window_enable,
    input logic [26:0] window_base_line,
    input logic req_valid,req_write,
    input logic [25:0] req_addr,
    input logic [15:0] req_wdata,
    input logic [5:0] req_len,
    output logic req_ready,
    output logic rsp_valid,rsp_error,rsp_last,
    output logic [15:0] rsp_data,
    input logic rsp_ready,
    output logic [26:0] av_address,
    output logic [7:0] av_burstcount,
    output logic av_read,av_write,
    output logic [255:0] av_writedata,
    output logic [31:0] av_byteenable,
    input logic av_waitrequest,av_readdatavalid,
    input logic [255:0] av_readdata
);
    wire [27:0] window_end={1'b0,window_base_line}+28'h0400000;
    wire legal_window=window_enable && (window_end<=28'h2000000);
    wire [26:0] last_addr={1'b0,req_addr}+{21'b0,req_len}-27'd1;
    wire legal_req=legal_window && req_len!=0 && req_len<=32 &&
        (!req_write || req_len==1) && !last_addr[26];
    typedef enum logic [2:0] {IDLE,READ_STREAM,WRITE_COMMAND,WRITE_REPLY,ERROR_REPLY} state_t;
    state_t state;
    logic [26:0] base;
    logic [25:0] cursor;
    logic [5:0] remaining;
    logic [15:0] write_data;
    // Extra bit on next_issue is essential: the sentinel following
    // native line 0x3fffff is 0x400000, not a wrapped line zero.
    logic [22:0] next_issue,last_line;
    logic pending;
    logic [1:0] count;
    logic head,tail;
    logic [255:0] line0,line1;
    wire [255:0] front=head?line1:line0;
    wire [3:0] lane=cursor[3:0];

    assign req_ready=!rst&&state==IDLE;
    assign rsp_valid=!rst&&((state==READ_STREAM&&count!=0)||state==WRITE_REPLY||state==ERROR_REPLY);
    assign rsp_error=state==ERROR_REPLY;
    assign rsp_last=state!=READ_STREAM||remaining==1;
    assign rsp_data=state==READ_STREAM&&count!=0?front[lane*16+:16]:16'b0;
    // With no pending native response, a held offer cannot lose its
    // free slot: consumer progress can only decrease FIFO occupancy.
    assign av_read=!rst&&state==READ_STREAM&&!pending&&count<2&&next_issue<=last_line;
    assign av_write=!rst&&state==WRITE_COMMAND;
    assign av_address=base+(state==READ_STREAM?{4'b0,next_issue}:{5'b0,cursor[25:4]});
    assign av_burstcount=8'd1;
    // Unused read write-data stays constant even if cursor advances
    // while the following read command is stalled on waitrequest.
    always_comb begin
        av_writedata=0;
        if(state==WRITE_COMMAND)av_writedata[lane*16+:16]=write_data;
    end
    assign av_byteenable=state==WRITE_COMMAND?(32'h3<<(lane*2)):32'hffffffff;

    wire accept_native=av_read&&!av_waitrequest;
    // Also accepts an immediate response on the command acceptance edge.
    wire push=!rst&&state==READ_STREAM&&av_readdatavalid&&(pending||accept_native);
    wire consume_read=rsp_valid&&rsp_ready&&state==READ_STREAM;
    wire pop=consume_read&&(lane==15||remaining==1);

    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;base<=0;cursor<=0;remaining<=0;write_data<=0;
            next_issue<=0;last_line<=0;pending<=0;count<=0;head<=0;tail<=0;
            line0<=0;line1<=0;
        end else case(state)
            IDLE:if(req_valid&&req_ready)begin
                if(!legal_req)state<=ERROR_REPLY;
                else begin
                    base<=window_base_line;cursor<=req_addr;remaining<=req_len;write_data<=req_wdata;
                    next_issue<={1'b0,req_addr[25:4]};last_line<={1'b0,last_addr[25:4]};
                    pending<=0;count<=0;head<=0;tail<=0;
                    state<=req_write?WRITE_COMMAND:READ_STREAM;
                end
            end
            READ_STREAM:begin
                if(accept_native)next_issue<=next_issue+1'b1;
                if(push)begin
                    pending<=0;
                    if(tail)line1<=av_readdata;else line0<=av_readdata;
                    tail<=~tail;
                end else if(accept_native)pending<=1;
                if(pop)head<=~head;
                // Simultaneous pop/push crosses independent slots; no
                // count update. A response never overwrites the held head.
                case({push,pop})
                    2'b10:count<=count+1'b1;
                    2'b01:count<=count-1'b1;
                    default:;
                endcase
                if(consume_read)begin
                    if(remaining==1)state<=IDLE;
                    else begin remaining<=remaining-1'b1;cursor<=cursor+1'b1;end
                end
            end
            WRITE_COMMAND:if(!av_waitrequest)state<=WRITE_REPLY;
            WRITE_REPLY,ERROR_REPLY:if(rsp_ready)state<=IDLE;
            default:state<=IDLE;
        endcase
    end
endmodule

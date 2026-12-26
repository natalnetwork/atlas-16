// M3h1: logical 128 MiB Atlas memory bus -> 256-bit Avalon-MM DDR port.
// This is *not* a physical HPS binding. The dedicated f2h_sdram0_data
// Stage A metadata declares WORD addressing, 27-bit line address,
// 256-bit data, 32 byte enables, and 8-bit burstcount.
// Board wrapper must ensure exclusive reserved memory, valid HPS
// calibration/bridge, and a shared reset gate before enabling this port.
// window_enable/base are a capability from that wrapper, not guest MMIO.
// Hold capability stable until quiescent; an accepted Avalon command
// cannot be aborted on local reset or while waitrequest is asserted.
module atlas_hps_ddr_backend(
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
    // 1 GiB board DDR = 2^25 32-byte lines, logical Atlas aperture
    // = 2^22 lines. The base is deliberately not hardcoded.
    wire [27:0] window_end={1'b0,window_base_line}+28'h0400000;
    wire legal_window=window_enable && (window_end<=28'h2000000);
    wire [26:0] last_addr={1'b0,req_addr}+{21'b0,req_len}-27'd1;
    wire legal_req=legal_window && req_len!=0 && req_len<=32 &&
        (!req_write || req_len==1) && !last_addr[26];
    typedef enum logic [2:0] {IDLE,COMMAND,READ_PENDING,READ_REPLY,WRITE_REPLY,ERROR_REPLY} state_t;
    state_t state;
    logic [26:0] base;
    logic [25:0] cursor;
    logic [5:0] remaining;
    logic [15:0] write_data;
    logic writing;
    logic [255:0] read_line;
    wire [3:0] lane=cursor[3:0];
    always_comb begin
        req_ready=!rst&&state==IDLE;
        rsp_valid=!rst&&(state==READ_REPLY||state==WRITE_REPLY||state==ERROR_REPLY);
        rsp_error=state==ERROR_REPLY;
        rsp_last=state!=READ_REPLY||remaining==1;
        rsp_data=state==READ_REPLY?read_line[lane*16+:16]:16'b0;
        av_address=base+{5'b0,cursor[25:4]};
        av_burstcount=8'd1;
        av_read=!rst&&state==COMMAND&&!writing;
        av_write=!rst&&state==COMMAND&&writing;
        av_writedata=0;
        av_writedata[lane*16+:16]=write_data;
        av_byteenable=writing?(32'h3<<(lane*2)):32'hffffffff;
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;base<=0;cursor<=0;remaining<=0;write_data<=0;writing<=0;read_line<=0;
        end else case(state)
            IDLE:if(req_valid&&req_ready)begin
                if(!legal_req)state<=ERROR_REPLY;
                else begin
                    base<=window_base_line;cursor<=req_addr;remaining<=req_len;
                    write_data<=req_wdata;writing<=req_write;state<=COMMAND;
                end
            end
            COMMAND:if(!av_waitrequest)begin
                if(writing)state<=WRITE_REPLY;
                else if(av_readdatavalid)begin read_line<=av_readdata;state<=READ_REPLY;end
                else state<=READ_PENDING;
            end
            READ_PENDING:if(av_readdatavalid)begin read_line<=av_readdata;state<=READ_REPLY;end
            READ_REPLY:if(rsp_ready)begin
                if(remaining==1)state<=IDLE;
                else begin
                    remaining<=remaining-1'b1;cursor<=cursor+1'b1;
                    if(lane==15)state<=COMMAND;
                end
            end
            WRITE_REPLY,ERROR_REPLY:if(rsp_ready)state<=IDLE;
            default:state<=IDLE;
        endcase
    end
endmodule

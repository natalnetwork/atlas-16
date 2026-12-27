// Capability guard for the optional DDR3 path. This module has no guest
// configuration interface: cfg_verified/base and enable_request must
// eventually come from a trusted boot-owned reservation mechanism.
// A soft reset/release sequence asserts quiesce_request, waits for
// quiescent while the client continues consuming responses, then resets
// the client or releases its reserved memory. Do not reset the client
// prematurely. port_rst is ONLY the corresponding HPS Avalon peer reset.
// The reservation must remain owned until quiescent (including loss of
// hps_ready); if the peer stalls forever, do not release/reset independently.
module atlas_hps_ddr_prefetch_guard(
    input logic clk,port_rst,hps_ready,cfg_verified,enable_request,quiesce_request,
    input logic [26:0] cfg_base_line,
    output logic enabled,quiescent,config_rejected,port_reset_active,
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
    typedef enum logic [1:0] {DISABLED,ACTIVE,DRAIN} state_t;
    state_t state;
    logic pending;
    logic [26:0] base;
    wire valid_config=cfg_verified&&hps_ready&&
        ({1'b0,cfg_base_line}+28'h0400000<=28'h2000000);
    wire revoke=quiesce_request||!hps_ready;
    // Disabled ordinary requests are allowed through *only* for the
    // backend's terminal error response. A quiesce request prevents
    // even these logical transactions to provide a stable idle boundary.
    wire allow_req=!port_rst&&!enable_request&&!quiesce_request&&
        (state==DISABLED||(state==ACTIVE&&!revoke));
    wire b_ready;
    assign port_reset_active=port_rst;
    assign enabled=!port_rst&&state==ACTIVE&&!revoke;
    assign quiescent=!port_rst&&state==DISABLED&&!pending;
    assign req_ready=allow_req&&b_ready;
    atlas_hps_ddr_backend_prefetch backend(.clk(clk),.rst(port_rst),
        .window_enable(enabled),.window_base_line(base),
        .req_valid(req_valid&&allow_req),.req_write(req_write),.req_addr(req_addr),
        .req_wdata(req_wdata),.req_len(req_len),.req_ready(b_ready),
        .rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),.rsp_ready(rsp_ready),
        .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),
        .av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),
        .av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
    wire accepted=req_valid&&req_ready;
    wire completed=rsp_valid&&rsp_ready&&rsp_last;
    always_ff @(posedge clk)begin
        if(port_rst)begin state<=DISABLED;pending<=0;base<=0;config_rejected<=0;end
        else begin
            config_rejected<=0;
            if(accepted)pending<=1;
            if(completed)pending<=0;
            if(enable_request)begin
                if(state==DISABLED&&!pending&&!quiesce_request&&valid_config)begin
                    base<=cfg_base_line;state<=ACTIVE;
                end else config_rejected<=1;
            end
            case(state)
                ACTIVE:if(revoke)begin
                    if(pending&&!completed)state<=DRAIN;
                    else state<=DISABLED;
                end
                DRAIN:if(!pending||completed)state<=DISABLED;
                default: ;
            endcase
        end
    end
endmodule

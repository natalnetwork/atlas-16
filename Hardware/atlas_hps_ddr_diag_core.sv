// Standalone diagnostic, not guest CPU. Full destructive scan of ONLY
// an independently verified exclusive HPS DDR reservation. No accepted
// data request before host ARM + base readback + separate START.
// Local KEY reset is a client reset; bridge drains old accepted commands.
// Host revocation keeps reservation until guard and client both quiescent.
module atlas_hps_ddr_diag_core #(
    parameter integer WORD_COUNT=67108864,
    parameter FPGA_HDMI_INIT=1
)(
    input logic clk,board_rst,port_rst,
    input logic [4:0] host_addr,
    input logic [31:0] host_wdata,
    input logic host_write,host_read,
    output logic [31:0] host_rdata,
    output logic hps_ready,cfg_verified,enable_request,quiesce_request,
    output logic [26:0] cfg_base_line,
    input logic guard_enabled,guard_quiescent,guard_config_rejected,
    output logic req_valid,req_write,
    output logic [25:0] req_addr,
    output logic [15:0] req_wdata,
    output logic [5:0] req_len,
    input logic req_ready,rsp_valid,rsp_error,rsp_last,
    input logic [15:0] rsp_data,
    output logic rsp_ready,
    output logic [5:0] LED,
    output logic HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output logic [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA
);
    (* async_reg = "true" *) logic [2:0] reset_pipe=3'b111;
    always_ff @(posedge clk or posedge board_rst)
        if(board_rst)reset_pipe<=3'b111;else reset_pipe<={reset_pipe[1:0],1'b0};
    wire sys_rst=board_rst||(|reset_pipe);
    wire client_hold,client_drained,core_write,core_read;
    logic [31:0] core_rdata;
    wire [2:0] state_code;
    wire [1:0] phase,first_phase,last_phase;
    wire [25:0] position,first_addr,last_addr;
    wire [15:0] first_expected,first_actual,last_expected,last_actual;
    wire [31:0] words_written,words_verified,errors;
    wire backend_fault=guard_config_rejected;
    atlas_ddr_host_control control(.clk(clk),.port_rst(port_rst),.clock_ready(1'b1),.host_addr(host_addr),.host_wdata(host_wdata),.host_write(host_write),.host_read(host_read),
        .core_rdata(core_rdata),.host_rdata(host_rdata),.core_write(core_write),.core_read(core_read),
        .guard_enabled(guard_enabled),.guard_quiescent(guard_quiescent),.guard_config_rejected(guard_config_rejected),.client_drained(client_drained),
        .hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.client_hold(client_hold),.cfg_base_line(cfg_base_line));
    // Diagnostic-only mailbox map. Word 3 is read count but still stages
    // the verified byte base on host writes while disabled. Word 11 is
    // the accepted native line base for readback before START.
    always_comb case(host_addr)
        0:core_rdata=32'h44445231; // DDR1 diagnostic ABI
        1:core_rdata={24'b0,2'b0,guard_enabled,errors!=0,state_code==3,state_code};
        2:core_rdata={6'b0,position};
        3:core_rdata=words_written;
        4:core_rdata=words_verified;
        5:core_rdata=errors;
        6:core_rdata={6'b0,first_addr};
        7:core_rdata={first_expected,first_actual};
        8:core_rdata={6'b0,last_addr};
        9:core_rdata={last_expected,last_actual};
        10:core_rdata={26'b0,last_phase,first_phase,phase};
        11:core_rdata={5'b0,cfg_base_line};
        default:core_rdata=0;
    endcase
    wire c_req_valid,c_req_ready,c_req_write,c_rsp_valid,c_rsp_ready,c_rsp_error,c_rsp_last;
    wire [25:0] c_req_addr;
    wire [15:0] c_req_wdata,c_rsp_data;
    wire [5:0] c_req_len;
    wire scanner_rst=sys_rst||client_hold||port_rst;
    atlas_xsd_full_memtest #(.WORD_COUNT(WORD_COUNT)) tester(.clk(clk),.rst(scanner_rst),.initialized(guard_enabled),.backend_fault(backend_fault),
        .req_valid(c_req_valid),.req_ready(c_req_ready),.req_addr(c_req_addr),.req_write(c_req_write),.req_wdata(c_req_wdata),.req_len(c_req_len),
        .rsp_valid(c_rsp_valid),.rsp_ready(c_rsp_ready),.rsp_data(c_rsp_data),.rsp_error(c_rsp_error),.rsp_last(c_rsp_last),
        .state_code(state_code),.phase(phase),.position(position),.words_written(words_written),.words_verified(words_verified),.errors(errors),
        .first_addr(first_addr),.first_expected(first_expected),.first_actual(first_actual),.first_phase(first_phase),
        .last_addr(last_addr),.last_expected(last_expected),.last_actual(last_actual),.last_phase(last_phase));
    atlas_ddr_client_bridge bridge(.clk(clk),.port_rst(port_rst),.client_rst(scanner_rst),.drained(client_drained),
        .c_req_valid(c_req_valid),.c_req_ready(c_req_ready),.c_req_addr(c_req_addr),.c_req_write(c_req_write),.c_req_wdata(c_req_wdata),.c_req_len(c_req_len),
        .c_rsp_valid(c_rsp_valid),.c_rsp_ready(c_rsp_ready),.c_rsp_data(c_rsp_data),.c_rsp_error(c_rsp_error),.c_rsp_last(c_rsp_last),
        .m_req_valid(req_valid),.m_req_ready(req_ready),.m_req_addr(req_addr),.m_req_write(req_write),.m_req_wdata(req_wdata),.m_req_len(req_len),
        .m_rsp_valid(rsp_valid),.m_rsp_ready(rsp_ready),.m_rsp_data(rsp_data),.m_rsp_error(rsp_error),.m_rsp_last(rsp_last));
    // Pixel engine entirely independent of DDR and guard readiness.
    wire pix_clk,pix_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(1)) clkgen(.clk_50mhz(clk),.board_rst(sys_rst),.clk_25mhz(pix_clk),.pixel_rst(pix_rst));
    assign HDMI_TX_CLK=~pix_clk;
    wire hdmi_ready,hdmi_failed;
    generate if(FPGA_HDMI_INIT)begin : hdmi_configured
        wire scl_low,sda_low;
        assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
        atlas_diag_hdmi_init hdmi(.clk(clk),.rst(sys_rst),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
            .scl_low(scl_low),.sda_low(sda_low),.ready(hdmi_ready),.failed(hdmi_failed));
    end else begin : hdmi_external
        assign HDMI_I2C_SCL=1'bz;assign HDMI_I2C_SDA=1'bz;assign hdmi_ready=1'b1;assign hdmi_failed=1'b0;
    end endgenerate
    wire [246:0] sys_snapshot={state_code,phase,position,words_written,words_verified,errors,
        first_addr,first_expected,first_actual,first_phase,last_addr,last_expected,last_actual,last_phase};
    wire [246:0] pix_snapshot;wire snapshot_request;
    atlas_diag_snapshot snapshot(.sys_clk(clk),.sys_rst(sys_rst),.sys_data(sys_snapshot),.pix_clk(pix_clk),.pix_rst(pix_rst),.pix_request(snapshot_request),.pix_data(pix_snapshot));
    atlas_xsd_memtest_screen #(.HPS_DDR_PROFILE(1)) screen(.pix_clk(pix_clk),.pix_rst(pix_rst),.snapshot(pix_snapshot),.snapshot_request(snapshot_request),
        .hs(HDMI_TX_HS),.vs(HDMI_TX_VS),.de(HDMI_TX_DE),.rgb(HDMI_TX_D),.hcount(),.vcount());
    assign LED[0]=guard_enabled;
    assign LED[1]=words_written[20]^words_verified[20];
    assign LED[2]=state_code==3&&errors==0;
    assign LED[3]=errors!=0||backend_fault||hdmi_failed;
    assign LED[4]=state_code==3||state_code==4;
    assign LED[5]=hdmi_ready;
endmodule

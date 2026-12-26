// Standalone destructive *volatile SDRAM* full-scan diagnostic with
// independent FPGA text/raster HDMI output. No HPS/SD or flash access.
// XSD v2.5 on GPIO0/JP1 only. New fit/pin/timing review required.
module atlas_xsd_full_diag_top #(
    parameter integer WORD_COUNT=67108864
)(
    input wire CLOCK_50,
    input wire [0:0] KEY,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output wire [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA,
    output wire SDRAM_CLK,SDRAM_CS1,SDRAM_nRAS,SDRAM_nCAS,SDRAM_nWE,
    output wire [12:0] SDRAM_A,
    output wire [1:0] SDRAM_BA,
    inout wire [15:0] SDRAM_DQ
);
    wire board_rst=~KEY[0];
    (* async_reg = "true" *) logic [2:0] reset_pipe=3'b111;
    always_ff @(posedge CLOCK_50 or posedge board_rst)
        if(board_rst) reset_pipe<=3'b111;
        else reset_pipe<={reset_pipe[1:0],1'b0};
    wire sys_rst=board_rst||(|reset_pipe);
    wire pix_clk,pix_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(1)) clkgen(.clk_50mhz(CLOCK_50),.board_rst(sys_rst),.clk_25mhz(pix_clk),.pixel_rst(pix_rst));
    assign HDMI_TX_CLK=~pix_clk;
    wire hdmi_ready,hdmi_failed,scl_low,sda_low;
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;
    assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    atlas_diag_hdmi_init hdmi(.clk(CLOCK_50),.rst(sys_rst),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
        .scl_low(scl_low),.sda_low(sda_low),.ready(hdmi_ready),.failed(hdmi_failed));

    wire req_valid,req_ready,req_write,rsp_valid,rsp_ready,rsp_error,rsp_last,initialized,backend_fault,busy;
    wire [25:0] req_addr,position,first_addr,last_addr;
    wire [15:0] req_wdata,rsp_data,dq_sample,dq_out,first_expected,first_actual,last_expected,last_actual;
    wire [5:0] req_len;
    wire [12:0] addr;
    wire [1:0] bank,phase,first_phase,last_phase;
    wire [2:0] cmd,state_code;
    wire chip,dq_oe;
    wire [31:0] words_written,words_verified,errors;
    atlas_xsd_full_memtest #(.WORD_COUNT(WORD_COUNT)) tester(.clk(CLOCK_50),.rst(sys_rst),.initialized(initialized),.backend_fault(backend_fault),
        .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
        .state_code(state_code),.phase(phase),.position(position),.words_written(words_written),.words_verified(words_verified),.errors(errors),
        .first_addr(first_addr),.first_expected(first_expected),.first_actual(first_actual),.first_phase(first_phase),
        .last_addr(last_addr),.last_expected(last_expected),.last_actual(last_actual),.last_phase(last_phase));
    atlas_xsd_backend controller(.clk(CLOCK_50),.rst(sys_rst),.req_valid(req_valid),.req_ready(req_ready),
        .req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),.initialized(initialized),.deadline_fault(backend_fault),
        .traffic_busy(busy),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    atlas_xsd_phy phy(.clk(CLOCK_50),.rst(sys_rst),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample),
        .sdram_clk(SDRAM_CLK),.sdram_cmd({SDRAM_nRAS,SDRAM_nCAS,SDRAM_nWE}),.sdram_cs(SDRAM_CS1),
        .sdram_addr(SDRAM_A),.sdram_bank(SDRAM_BA),.sdram_dq(SDRAM_DQ));
    wire [246:0] sys_snapshot={state_code,phase,position,words_written,words_verified,errors,
        first_addr,first_expected,first_actual,first_phase,last_addr,last_expected,last_actual,last_phase};
    wire [246:0] pix_snapshot;
    wire snapshot_request;
    atlas_diag_snapshot snapshot(.sys_clk(CLOCK_50),.sys_rst(sys_rst),.sys_data(sys_snapshot),
        .pix_clk(pix_clk),.pix_rst(pix_rst),.pix_request(snapshot_request),.pix_data(pix_snapshot));
    atlas_xsd_memtest_screen screen(.pix_clk(pix_clk),.pix_rst(pix_rst),.snapshot(pix_snapshot),.snapshot_request(snapshot_request),
        .hs(HDMI_TX_HS),.vs(HDMI_TX_VS),.de(HDMI_TX_DE),.rgb(HDMI_TX_D),.hcount(),.vcount());
    assign LED[0]=initialized;
    assign LED[1]=words_written[20]^words_verified[20];
    assign LED[2]=state_code==3&&errors==0;
    assign LED[3]=errors!=0||backend_fault||hdmi_failed;
    assign LED[4]=state_code==3||state_code==4;
    assign LED[5]=hdmi_ready;
endmodule

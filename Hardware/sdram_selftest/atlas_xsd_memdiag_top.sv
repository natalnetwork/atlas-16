// Dedicated XSD v2.5 GPIO0/JP1 RAM scratch selftest, DE10-Nano.
// Check exact connector, Quartus pins, IO delay and timing before loading.
// Not compatible with arbitrary SDRAM module revisions or GPIO1/JP7.
module atlas_xsd_memdiag_top (
    input wire CLOCK_50,
    input wire [0:0] KEY,
    output wire [5:0] LED,
    output wire SDRAM_CLK,SDRAM_CS1,SDRAM_nRAS,SDRAM_nCAS,SDRAM_nWE,
    output wire [12:0] SDRAM_A,
    output wire [1:0] SDRAM_BA,
    inout wire [15:0] SDRAM_DQ
);
    // Asynchronous press, synchronous release across local 50 MHz domain.
    logic [2:0] reset_pipe=3'b111;
    always_ff @(posedge CLOCK_50 or negedge KEY[0])
        if(!KEY[0]) reset_pipe<=3'b111;
        else reset_pipe<={reset_pipe[1:0],1'b0};
    wire rst=|reset_pipe;
    wire req_valid,req_ready,req_write,rsp_valid,rsp_ready,rsp_error,rsp_last,initialized,backend_fault,busy;
    wire [25:0] req_addr;
    wire [15:0] req_wdata,rsp_data,dq_sample,dq_out,passes;
    wire [5:0] req_len;
    wire [12:0] addr;
    wire [1:0] bank,fail_stage;
    wire [2:0] cmd;
    wire chip,dq_oe,passed,failed;
    atlas_xsd_memdiag_core core(.clk(CLOCK_50),.rst(rst),.backend_fault(backend_fault),
        .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),
        .req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),.pass_count(passes),
        .passed(passed),.failed(failed),.fail_stage(fail_stage),.failed_addr(),.expected_data(),.actual_data());
    atlas_xsd_backend controller(.clk(CLOCK_50),.rst(rst),.req_valid(req_valid),.req_ready(req_ready),
        .req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),
        .rsp_last(rsp_last),.initialized(initialized),.deadline_fault(backend_fault),.traffic_busy(busy),
        .cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    atlas_xsd_phy phy(.clk(CLOCK_50),.rst(rst),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),
        .dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample),.sdram_clk(SDRAM_CLK),
        .sdram_cmd({SDRAM_nRAS,SDRAM_nCAS,SDRAM_nWE}),.sdram_cs(SDRAM_CS1),
        .sdram_addr(SDRAM_A),.sdram_bank(SDRAM_BA),.sdram_dq(SDRAM_DQ));
    assign LED[0]=initialized;
    assign LED[1]=passes[13]; // visible pass counter heartbeat
    assign LED[2]=passed;     // full two-polarity pass, sticky
    assign LED[3]=failed|backend_fault;
    assign LED[5:4]=fail_stage;
endmodule

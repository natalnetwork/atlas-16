`timescale 1ns/1ps
module tb_xsd_phy #(parameter real READ_DELAY_NS=14.0, parameter integer CLOCK_HALF_NS=10, parameter integer REFRESH_LIMIT=350);
    reg clk=0,rst=1,req_valid=0,req_write=0,rsp_ready=0;
    always #(CLOCK_HALF_NS) clk=~clk;
    reg [25:0] req_addr=0;
    reg [15:0] req_wdata=0;
    reg [5:0] req_len=0;
    wire req_ready,rsp_valid,rsp_last,rsp_error,initialized,fault,chip,dq_oe,busy;
    wire [2:0] cmd;
    wire [12:0] addr;
    wire [1:0] bank;
    wire [15:0] rsp_data,dq_out,dq_sample;
    wire sdram_clk,sdram_cs;
    wire [2:0] sdram_cmd;
    wire [12:0] sdram_addr;
    wire [1:0] sdram_bank;
    tri [15:0] sdram_dq;
    wire [15:0] device_data;
    wire device_data_valid;
    atlas_xsd_phy phy(.clk(clk),.rst(rst),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),
        .dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample),
        .sdram_clk(sdram_clk),.sdram_cmd(sdram_cmd),.sdram_cs(sdram_cs),
        .sdram_addr(sdram_addr),.sdram_bank(sdram_bank),.sdram_dq(sdram_dq));
    // Stress the observed 13.842 ns required read window with 14 ns
    // round-trip data arrival; also run a separate 5.4 ns case.
    // This is a relative delay fixture, not an electrical model.
    assign #(READ_DELAY_NS,READ_DELAY_NS,READ_DELAY_NS) sdram_dq=device_data_valid ? device_data : 16'hzzzz;
    always @(negedge clk) if(!rst && device_data_valid && phy.oe_q)
        $fatal(1,"physical DQ ownership overlap");
    atlas_xsd_backend dut(.clk(clk),.rst(rst),.req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),
        .req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),.initialized(initialized),.deadline_fault(fault),
        .traffic_busy(busy),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    xsd_command_model #(.REFRESH_LIMIT(REFRESH_LIMIT)) model(.clk(sdram_clk),.rst(rst),.cmd(sdram_cmd),.chip(sdram_cs),
        .addr(sdram_addr),.bank(sdram_bank),.dq_oe(phy.oe_q),.dq_out(sdram_dq),
        .dq_sample(device_data),.dq_read_valid(device_data_valid));
    integer checks=0,i,j,max_busy=0,age=0,requests=0,responses=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s req=%0d rsp=%0d",msg,requests,responses);end
    endtask
    always @(posedge clk) if(!rst) begin
        ck(!fault,"no maintenance deadline fault");
        if(busy) begin age=age+1;if(age>max_busy)max_busy=age;ck(age<=96,"physical worker bounded");end
        else age=0;
    end
    function automatic [15:0] pattern(input [25:0] a);
        pattern=a[15:0]^{a[23:16]^8'had,{6'b010110,a[25:24]}};
    endfunction
    task transact(input [25:0] a,input integer len,input logic wr,input [15:0] w,
        input logic bad,input integer stall,input logic custom_word);
        integer k,rr0;
        reg [15:0] value;
        begin
            @(negedge clk);
            req_valid=1;req_addr=a;req_len=6'(len);req_write=wr;req_wdata=w;
            while(!req_ready) @(negedge clk);
            @(posedge clk);requests=requests+1;@(negedge clk);req_valid=0;
            req_addr=0;req_len=0;req_write=0;req_wdata=0;
            wait(rsp_valid);@(negedge clk);
            rr0=model.refresh_count0+model.refresh_count1;
            for(k=0;k<(bad||wr?1:len);k=k+1) begin
                while(!rsp_valid) @(negedge clk);
                value=bad||wr ? 16'h0 : (custom_word ? w : pattern(a+26'(k)));
                ck(rsp_data===value&&rsp_error==bad&&rsp_last==(bad||wr||k==len-1),"exact result");
                repeat(stall) begin
                    @(negedge clk);ck(rsp_valid&&rsp_data===value&&!busy&&!req_ready,"buffer survives periodic refresh");
                end
                rsp_ready=1;@(posedge clk);responses=responses+1;@(negedge clk);rsp_ready=0;
            end
            if(stall>=350) ck(model.refresh_count0+model.refresh_count1>rr0,"refresh made progress during stalled response");
            ck(!rsp_valid,"no extra beat");
        end
    endtask
    initial begin
        repeat(4) @(negedge clk);rst=0;
        // First request offered throughout power-up MUST remain pending.
        transact(26'h3ffffff,1,0,0,0,0,0);
        for(i=1;i<=32;i=i+1)for(j=0;j<8;j=j+1)
            transact(26'h1fffff8+26'(j),i,0,0,0,(i+j)%3,0);
        transact(26'h07ffffe,32,0,0,0,700,0);
        transact(26'h1ffffff,1,1,16'h0123,0,0,0);
        transact(26'h2000000,1,1,16'hfedc,0,0,0);
        transact(26'h1ffffff,1,0,16'h0123,0,750,1);
        transact(26'h2000000,1,0,16'hfedc,0,750,1);
        transact(26'h3ffffff,2,0,0,1,500,0);
        transact(0,33,0,0,1,0,0);
        ck(initialized&&max_busy<=96&&model.refresh_count0>20&&model.refresh_count1>20,"integrated dual-chip refresh and bounded worker");
        $display("PASS XSD PHY launch/capture %0d checks model_checks=%0d req=%0d rsp=%0d refresh=%0d/%0d max_gap=%0d max_busy=%0d",
            checks,model.checks,requests,responses,model.refresh_count0,model.refresh_count1,model.max_refresh_gap,max_busy);
        $finish;
    end
    initial begin #6000000; $fatal(1,"backend timeout");end
endmodule

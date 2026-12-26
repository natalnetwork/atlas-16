`timescale 1ns/1ps
module tb_xsd_memdiag;
    reg clk=0,rst=1,inject=0;
    always #10 clk=~clk;
    wire req_valid,req_ready,req_write,rsp_valid,rsp_ready,rsp_error,rsp_last,initialized,backend_fault,busy;
    wire [25:0] req_addr,failed_addr;
    wire [15:0] req_wdata,rsp_data,dq_sample,dq_out,passes,expected_data,actual_data,device_word;
    wire [5:0] req_len;
    wire [12:0] addr,saddr;
    wire [1:0] bank,sbank,fail_stage;
    wire [2:0] cmd,scmd;
    wire chip,dq_oe,sclk,scs,device_valid,passed,failed;
    tri [15:0] sdq;
    atlas_xsd_memdiag_core core(.clk(clk),.rst(rst),.backend_fault(backend_fault),
        .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),
        .req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),.pass_count(passes),
        .passed(passed),.failed(failed),.fail_stage(fail_stage),.failed_addr(failed_addr),
        .expected_data(expected_data),.actual_data(actual_data));
    atlas_xsd_backend controller(.clk(clk),.rst(rst),.req_valid(req_valid),.req_ready(req_ready),
        .req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),
        .rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
        .initialized(initialized),.deadline_fault(backend_fault),.traffic_busy(busy),
        .cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    atlas_xsd_phy phy(.clk(clk),.rst(rst),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),
        .dq_sample(dq_sample),.sdram_clk(sclk),.sdram_cmd(scmd),.sdram_cs(scs),.sdram_addr(saddr),.sdram_bank(sbank),.sdram_dq(sdq));
    assign #(5.4,5.4,5.4) sdq=device_valid ? (device_word ^ (inject ? 16'h0001 : 16'h0000)) : 16'hzzzz;
    xsd_command_model model(.clk(sclk),.rst(rst),.cmd(scmd),.chip(scs),.addr(saddr),.bank(sbank),
        .dq_oe(phy.oe_q),.dq_out(sdq),.dq_sample(device_word),.dq_read_valid(device_valid));
    integer checks=0;
    task ck(input logic ok,input string m);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s checks=%0d passes=%0d",m,checks,passes);end
    endtask
    always @(posedge clk) if(!rst) begin
        ck(!backend_fault,"no refresh timeout");
        if(passed&&!inject)ck(!failed,"clean pass stays clean");
        if(failed)ck(!req_valid&&!rsp_ready,"fail-stop master idle");
    end
    initial begin
        repeat(4)@(negedge clk);rst=0;
        wait(passed||failed);@(negedge clk);
        ck(passed&&!failed&&passes==1&&initialized,"both pattern phases pass");
        ck(model.write_count>=344&&model.read_count>=120,"all diagnostic operations executed");
        ck(model.refresh_count0>0&&model.refresh_count1>0,"refresh both chips");
        inject=1;
        wait(failed);@(negedge clk);
        ck(failed&&fail_stage!=0&&actual_data!==expected_data,"injected DQ error latched");
        repeat(400)@(negedge clk);
        ck(failed&&passed&&passes==1&&model.refresh_count0>0&&model.refresh_count1>0,"failure sticky, refresh continues");
        $display("PASS XSD RAM diagnostic %0d checks model_checks=%0d writes=%0d reads=%0d passes=%0d injected_failure_stage=%0d",checks,model.checks,model.write_count,model.read_count,passes,fail_stage);
        $finish;
    end
    initial begin #2000000;$fatal(1,"memdiag timeout");end
endmodule

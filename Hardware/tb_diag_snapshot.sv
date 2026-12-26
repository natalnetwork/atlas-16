`timescale 1ns/1ps
module tb_diag_snapshot;
    reg sys=0,pix=0,sr=1,pr=1,request=0;
    always #10 sys=~sys;
    always #17 pix=~pix;
    reg [31:0] data=0;
    wire [31:0] received;
    atlas_diag_snapshot #(.WIDTH(32)) dut(.sys_clk(sys),.sys_rst(sr),.sys_data(data),
        .pix_clk(pix),.pix_rst(pr),.pix_request(request),.pix_data(received));
    integer checks=0,i;
    task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s",msg);end endtask
    initial begin
        repeat(4)@(negedge sys);sr=0;repeat(2)@(negedge pix);pr=0;
        for(i=1;i<=200;i=i+1)begin
            @(negedge sys);data=32'h5ab04500+i;
            @(negedge pix);request=1;@(negedge pix);request=0;
            repeat(8)@(negedge pix);ck(received===32'h5ab04500+i,"coherent captured payload");
            @(negedge sys);data=~data;repeat(4)@(negedge pix);ck(received===32'h5ab04500+i,"holds until next request");
        end
        $display("PASS diagnostic snapshot CDC %0d checks",checks);$finish;
    end
    initial begin #2000000;$fatal(1,"snapshot timeout");end
endmodule

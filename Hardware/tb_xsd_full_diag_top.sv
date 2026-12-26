`timescale 1ns/1ps
// Real full diagnostic wrapper, reduced memory range for host sim.
// Behavioral SDR PHY model with delayed device DQ; ACK-only HDMI sink.
module tb_xsd_full_diag_top #(parameter SLOW_MEMORY=0);
    reg clk=0;always #10 clk=~clk;
    reg [0:0] key=0;
    wire [5:0] led;
    wire hclk,hs,vs,de;
    wire [23:0] rgb;
    tri1 scl,sda;
    reg ack_drive=0,active=0;
    assign sda=ack_drive?1'b0:1'bz;
    wire sclk,scs,sras,scas,swe;
    wire [12:0] sa;
    wire [1:0] ba;
    tri [15:0] dq;
    wire [15:0] device_data;
    wire device_valid;
    reg inject=0;
    assign #(14.0,14.0,14.0) dq=device_valid?(device_data^(inject?16'h1:16'h0)):16'hzzzz;
    atlas_xsd_full_diag_top #(.WORD_COUNT(67)) dut(.CLOCK_50(clk),.KEY(key),.LED(led),
        .HDMI_TX_CLK(hclk),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
        .HDMI_I2C_SCL(scl),.HDMI_I2C_SDA(sda),.SDRAM_CLK(sclk),.SDRAM_CS1(scs),
        .SDRAM_nRAS(sras),.SDRAM_nCAS(scas),.SDRAM_nWE(swe),.SDRAM_A(sa),.SDRAM_BA(ba),.SDRAM_DQ(dq));
    wire model_rst=SLOW_MEMORY?dut.pix_rst:dut.sys_rst;
    xsd_command_model #(.REFRESH_LIMIT(SLOW_MEMORY?175:350)) model(.clk(sclk),.rst(model_rst),.cmd({sras,scas,swe}),.chip(scs),
        .addr(sa),.bank(ba),.dq_oe(dut.phy.oe_q),.dq_out(dq),.dq_sample(device_data),.dq_read_valid(device_valid));
    integer checks=0,count=0,transactions=0,x=0,y=0;
    time previous_sdram_edge=0;
    always @(posedge sclk) begin
        if(!model_rst&&previous_sdram_edge!=0)
            ck(($time-previous_sdram_edge)==(SLOW_MEMORY?40:20),"actual forwarded SDRAM clock period");
        previous_sdram_edge=$time;
    end
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s line=%0d col=%0d",msg,y,x);end endtask
    always @(negedge sda) if(scl&&key[0])begin active=1;count=0;end
    always @(posedge sda) if(scl&&active&&key[0])begin active=0;transactions=transactions+1;end
    always @(posedge scl) if(active&&key[0])count=count+1;
    always @(negedge scl) if(active&&key[0])ack_drive=count<27&&count%9==8;
    task run_case(input logic bad);
        begin
            @(negedge clk);#3;key=0;inject=bad;
            repeat(5)@(negedge clk);#3;key=1;
            wait(dut.state_code==3||dut.state_code==4);#1;
            ck(dut.state_code==3&&dut.initialized&&dut.words_written==268&&dut.words_verified==268,"scan completed");
            ck(dut.errors==(bad?268:0),"all injected mismatches counted");
            if(bad)ck(dut.first_addr==0&&dut.last_addr==66&&dut.first_phase==0&&dut.last_phase==3,"first last snapshot");
            wait(dut.hdmi_ready);#1;ck(!dut.hdmi_failed&&led[0]&&led[4]&&led[5],"HDMI configuration and init");
            ck(led[2]==!bad&&led[3]==bad,"board LED result");
            wait(dut.pix_snapshot===dut.sys_snapshot);#1;
            ck(dut.screen.errors==(bad?268:0)&&dut.screen.state_code==3,"HDMI receives stable result");
            ck(hclk===~dut.pix_clk,"correct forward clock polarity");
        end
    endtask
    initial begin
        run_case(0);run_case(1);
        ck(transactions>=62,"two complete HDMI configuration sequences");
        $display("PASS XSD full diagnostic top %0d checks, model_checks=%0d, two complete scans, HDMI status CDC",checks,model.checks);
        $finish;
    end
    initial begin #60000000;$fatal(1,"top timeout");end
endmodule

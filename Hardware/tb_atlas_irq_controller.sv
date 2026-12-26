`timescale 1ns/1ps
module tb_atlas_irq_controller;
    reg clk=0,rst=1,plus=1,wr=0,accept=0,return_commit=0;
    always #10 clk=~clk;
    reg [3:0] offset=0;
    reg [15:0] wdata=0;
    reg [7:0] events=0;
    wire [15:0] rdata;
    wire irq_valid,in_service,return_request;
    wire [2:0] irq_source,active_source;
    wire [14:0] vector;
    atlas_irq_controller dut(.clk(clk),.rst(rst),.hack_plus(plus),.source_events(events),.mmio_write(wr),.mmio_offset(offset),
       .mmio_wdata(wdata),.mmio_rdata(rdata),.irq_valid(irq_valid),.irq_source(irq_source),.irq_vector(vector),
       .irq_accept(accept),.in_service(in_service),.active_source(active_source),.return_request(return_request),.return_commit(return_commit));
    integer checks=0,i,mask_i,event_i,k,first;
    reg [7:0] eligible;
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s check=%0d",msg,checks);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task write_reg(input [3:0] regnum,input [15:0] value);
        begin @(negedge clk);offset=regnum;wdata=value;wr=1;#1;ck(!irq_valid,"no acceptance during control write");
            tick;@(negedge clk);wr=0;#1;end
    endtask
    task read_check(input [3:0] regnum,input [15:0] expected);
        begin @(negedge clk);offset=regnum;#1;ck(rdata===expected,"register read value");end
    endtask
    task pulse(input [7:0] mask);
        begin @(negedge clk);events=mask;tick;@(negedge clk);events=0;#1;end
    endtask
    task entry;
        begin @(negedge clk);accept=1;tick;@(negedge clk);accept=0;#1;ck(in_service&&!irq_valid,"non-nesting entry");end
    endtask
    task ret;
        begin @(negedge clk);return_commit=1;tick;@(negedge clk);return_commit=0;#1;ck(!in_service,"precise return commit");end
    endtask
    initial begin
        repeat(3)tick;@(negedge clk);rst=0;tick;
        for(i=0;i<16;i=i+1)read_check(4'(i),0);
        pulse(8'ha5);read_check(2,16'h00a5);ck(!irq_valid,"mask and global enable reset off");
        for(i=0;i<8;i=i+1)begin write_reg(4'(8+i),16'h8000+16'(32+i));read_check(4'(8+i),16'(32+i));end
        write_reg(1,16'hffff);read_check(1,16'h00ff);
        write_reg(0,16'hffff);read_check(0,1);
        ck(irq_valid&&irq_source==0&&vector==32,"priority low bit");
        entry;ck(active_source==0,"active source latched");read_check(2,16'ha5);
        pulse(8'ha7);read_check(2,16'ha7);ck(!irq_valid,"new event held during handler");
        @(negedge clk);accept=1;repeat(3)tick;@(negedge clk);accept=0;
        ck(in_service&&active_source==0,"nested acceptance ignored");
        // ACK source0 while new source0 occurs in same edge: set wins.
        @(negedge clk);offset=3;wr=1;wdata=1;events=1;tick;@(negedge clk);wr=0;events=0;
        read_check(2,16'ha7);write_reg(3,1);read_check(2,16'ha6);
        @(negedge clk);offset=5;wr=1;wdata=1;#1;ck(return_request&&in_service,"return request not commit");
        tick;@(negedge clk);wr=0;#1;ck(in_service,"return command does not clear context early");
        ret;ck(irq_valid&&irq_source==1&&vector==33,"next priority pending");
        entry;ret;ck(irq_valid&&irq_source==1,"unacked event retriggers");
        write_reg(3,16'hff);ck(!irq_valid,"ACK all");
        pulse(8'h80);write_reg(1,16'h000f);ck(!irq_valid,"masked source pending retained");read_check(2,16'h80);
        write_reg(1,16'h0080);ck(irq_valid&&irq_source==7&&vector==39,"unmask high source");
        @(negedge clk);wr=1;offset=0;wdata=0;accept=1;tick;@(negedge clk);wr=0;accept=0;
        ck(!irq_valid&&!in_service,"disable wins simultaneous attempted accept");
        write_reg(0,1);entry;
        @(negedge clk);plus=0;events=8'hff;wr=1;offset=1;wdata=16'hffff;accept=1;tick;
        ck(!irq_valid&&!in_service&&rdata===0&&!return_request,"Classic state isolated");
        @(negedge clk);events=0;wr=0;accept=0;plus=1;tick;
        for(i=0;i<16;i=i+1)read_check(4'(i),0);
        for(i=0;i<8;i=i+1)write_reg(4'(8+i),16'(32+i));
        write_reg(0,1);
        // Exhaustive eligibility and priority: all 256 event masks by all
        // 256 enable masks, including zero and simultaneous candidates.
        for(mask_i=0;mask_i<256;mask_i=mask_i+1)begin
            write_reg(1,16'(mask_i));
            for(event_i=0;event_i<256;event_i=event_i+1)begin
                write_reg(3,16'hff);
                pulse(8'(event_i));
                eligible=8'(mask_i)&8'(event_i);first=-1;
                for(k=0;k<8;k=k+1)if(eligible[k]&&first<0)first=k;
                if(first<0)ck(!irq_valid&&vector==0,"empty eligible");
                else ck(irq_valid&&irq_source==3'(first)&&vector==15'(32+first),"exhaustive fixed priority/vector");
            end
        end
        write_reg(3,16'hff);write_reg(5,1);ck(!return_request&&!in_service,"inactive return ignored");
        $display("PASS Hack+ IRQ controller %0d checks",checks);$finish;
    end
    initial begin #30000000;$fatal(1,"IRQ timeout");end
endmodule

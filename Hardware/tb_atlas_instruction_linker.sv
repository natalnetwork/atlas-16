// Actual CPU executes the generated common gates, not a toy linker VM.
`timescale 1ns/1ps
module tb_atlas_instruction_linker;
    reg clk=0,rst=1,hold_host=1;
    always #5 clk=~clk;
    reg [4:0] cmd=0;
    reg [2:0] load_count=1;
    reg expect_fail=1;
    reg [15:0] addr=0,data=0;
    wire ready,blocked,active,pending,load_fault,sel_fault,irq_fault;
    wire [15:0] written,verified,selector,instr,ma,mo;
    wire [2:0] pages;
    wire [1:0] selected;
    wire [14:0] pc;
    wire mw,retire;
    reg [15:0] expected[0:49151],ram[0:16383];
    reg [1023:0] fixture;
    integer done_pc,fail_pc,checks=0,retires=0,stores=0;
    wire [15:0] din=ma==16'h64a0 ? selector:(ma<16384?ram[ma[13:0]]:16'd0);
    atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(1'b0),
        .hack_plus(1'b1),.host_hold(hold_host),.load_cmd(cmd),.load_pages(load_count),
        .load_addr(addr),.load_data(data),.image_ready(ready),.cpu_blocked(blocked),
        .load_active(active),.verify_pending(pending),.loader_fault(load_fault),
        .written_words(written),.verified_words(verified),.published_pages(pages),
        .pc(pc),.instruction(instr),.selector_write(mw&&ma==16'h64a0),.selector_wdata(mo),
        .selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),
        .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0),.irq_forward(),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
        .clk(clk),.rst(blocked),.hold(1'b0),.instruction(instr),.mem_in(din),
        .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(),
        .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),
        .irq_mode(1'b1),.irq_valid(1'b0),.irq_vector(15'd0),.irq_accept(),
        .irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s pc=%h sel=%d",msg,pc,selected);end
    endtask
    always @(posedge clk)begin
        if(mw&&ma<16384)begin ram[ma[13:0]]<=mo;if(ma!=9998)stores=stores+1;end
        if(retire)begin
            retires=retires+1;
            ck(instr===expected[pc+(pc>=15'h6000 ? 8192*selected:0)],"exact linked instruction");
            if(!expect_fail)ck(pc!=fail_pc,"generated checked gate did not trap");
        end
    end
    task command(input [4:0] c,input [15:0] a,d);
        begin @(negedge clk);cmd=c;addr=a;data=d;@(posedge clk);#1;end
    endtask
    task load(input integer n);
        integer total;
        begin
            total=24576+8192*n;load_count=n;
            command(1,0,0);
            for(integer i=0;i<total;i=i+1)begin command(2,i,expected[i]);ck(written==i+1&&!ready,"write");end
            for(integer i=0;i<total;i=i+1)begin
                command(4,i,expected[i]);ck(pending,"check latency");
                command(0,0,0);ck(verified==i+1&&!pending&&!ready,"verify");
            end
            command(8,0,0);ck(ready&&blocked&&pages==n&&!load_fault,"publish");
            @(negedge clk);cmd=0;hold_host=0;
        end
    endtask
    initial begin
        if(!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("fail=%d",fail_pc))$fatal(1,"fixture labels missing");
        $readmemh(fixture,expected);
        for(integer i=0;i<16384;i=i+1)ram[i]=0;
        repeat(3)@(negedge clk);rst=0;
        // A manifest mismatch supplying only the base cannot make the
        // generated page1 gate alias page0. The selector readback traps.
        load(1);
        for(integer i=0;i<100&&pc!=fail_pc;i=i+1)begin @(posedge clk);#1;end
        ck(pc==fail_pc&&selected==0&&sel_fault&&stores==0,"missing page gate traps before entering any overlay");
        @(negedge clk);hold_host=1;cmd=0;expect_fail=0;
        @(posedge clk);#1;
        load(3);
        repeat(300)begin
            @(posedge clk);#1;
            if(pc==done_pc)begin
                ck(ram[20]==100&&ram[21]==101&&ram[22]==202&&ram[23]==101&&ram[24]==202&&stores==5&&ram[9998]==0,"generated gate path P1 -> P2 -> P0");
                ck(selected==0&&!sel_fault&&!irq_fault&&!load_fault,"selector restored, no faults");
                $display("PASS linked bank gates %0d checks, %0d retires, %0d RAM stores",checks,retires,stores);$finish;
            end
        end
        $fatal(1,"program timeout");
    end
    initial begin #15000000;$fatal(1,"loader timeout");end
endmodule

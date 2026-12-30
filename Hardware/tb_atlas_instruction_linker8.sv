// Exact post-link IR2 bytes are executed by the production synchronous CPU.
// No board, MMIO or physical programming; relative fixture selector only.
`timescale 1ns/1ps
module tb_atlas_instruction_linker8;
    reg clk=0,rst=1,hold_host=1;
    always #5 clk=~clk;
    reg [4:0] cmd=0;
    reg [3:0] load_count=0;
    reg expect_fail=1;
    reg [16:0] addr=0;
    reg [15:0] data=0;
    wire ready,blocked,active,pending,load_fault,sel_fault,irq_fault;
    wire [16:0] written,verified;
    wire [15:0] readback,selector,instr,ma,mo;
    wire [3:0] pages;
    wire [2:0] selected;
    wire [14:0] pc;
    wire mw,retire;
    reg [15:0] expected[0:90111],ram[0:16383];
    reg [1023:0] fixture;
    integer done_pc,fail_pc,checks=0,retires=0,stores=0;
    integer seen_mask=0;
    wire [15:0] din=ma==16'h64a0 ? selector:(ma<16384?ram[ma[13:0]]:16'd0);
    atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(1'b0),
        .hack_plus(1'b1),.host_hold(hold_host),.load_cmd(cmd),.load_pages(load_count),
        .load_addr(addr),.load_data(data),.image_ready(ready),.cpu_blocked(blocked),
        .load_active(active),.verify_pending(pending),.loader_fault(load_fault),
        .written_words(written),.verified_words(verified),.verified_read_data(readback),.published_pages(pages),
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
        checks=checks+1;
        if(ok!==1'b1)$fatal(1,"%s pc=%h sel=%d addr=%h",msg,pc,selected,addr);
    endtask
    always @(posedge clk)begin
        if(mw&&ma<16384)begin ram[ma[13:0]]<=mo;if(ma!=9998)stores=stores+1;end
        if(retire)begin
            retires=retires+1;
            ck(ready&&!blocked,"retire only after publication");
            ck(instr===expected[pc+(pc>=15'h6000 ? 8192*selected : 0)],"exact linked instruction");
            if(pc>=15'h6000)begin
                ck(!expect_fail,"partial image cannot enter wrong overlay");
                seen_mask=seen_mask|(1<<selected);
            end
            if(!expect_fail)ck(pc!=fail_pc,"full checked gate did not trap");
        end
    end
    task command(input [4:0] c,input [16:0] a,input [15:0] d);
        @(negedge clk);cmd=c;addr=a;data=d;@(posedge clk);#1;
    endtask
    task load(input integer n);
        integer total;
        total=24576+8192*n;load_count=n;
        command(1,0,0);
        ck(active&&!ready&&blocked,"candidate starts held");
        for(integer i=0;i<total;i=i+1)begin
            command(2,i,expected[i]);ck(written==i+1&&!ready,"write");
        end
        for(integer i=0;i<total;i=i+1)begin
            command(4,i,expected[i]);ck(pending,"check latency");
            command(0,0,0);ck(verified==i+1&&!pending&&!ready&&readback===expected[i],"verify");
        end
        command(8,0,0);ck(ready&&blocked&&pages==n&&!load_fault,"publish exact count");
        @(negedge clk);cmd=0;hold_host=0;
    endtask
    initial begin
        if(!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("fail=%d",fail_pc))
            $fatal(1,"fixture labels missing");
        $readmemh(fixture,expected);
        for(integer i=0;i<16384;i=i+1)ram[i]=0;
        repeat(3)@(negedge clk);rst=0;
        // Test-only prefix publication with missing bank7: selector readback
        // must trap before the physical page0 alias or any overlay executes.
        load(7);
        for(integer i=0;i<100&&pc!=fail_pc;i=i+1)begin @(posedge clk);#1;end
        ck(pc==fail_pc&&selected==0&&sel_fault&&stores==0&&seen_mask==0,"missing high page traps");
        @(negedge clk);hold_host=1;cmd=0;expect_fail=0;
        @(posedge clk);#1;
        load(8);
        for(integer i=0;i<500&&pc!=done_pc;i=i+1)begin @(posedge clk);#1;end
        ck(pc==done_pc&&seen_mask==255&&stores==16,"all eight linker page visits");
        for(integer i=0;i<8;i=i+1)begin
            ck(ram[40+i]==100+i,"page-specific output");
            ck(ram[50+i]==(i==7?12345:101+i),"D survives each gate");
        end
        ck(selected==0&&!sel_fault&&!irq_fault&&!load_fault&&ram[9998]==0,"no faults, scratch cleared, page zero");
        $display("PASS IR2 linked actual CPU %0d checks, %0d retires, %0d RAM stores",checks,retires,stores);
        $finish;
    end
    initial begin #20000000;$fatal(1,"loader timeout");end
endmodule

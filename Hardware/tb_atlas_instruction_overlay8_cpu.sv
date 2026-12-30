// Actual synchronous Hack CPU executes every bank and takes an IRQ in bank 7.
`timescale 1ns/1ps
module tb_atlas_instruction_overlay8_cpu;
    reg clk=0,rst=1,cpu_reset=0,host_hold=1,hold=0;
    always #5 clk=~clk;
    localparam integer TOTAL=90112;
    localparam [15:0] SEL=16'h64a0,RET=16'h6475;
    reg [4:0] cmd=0;
    reg [3:0] load_pages=0;
    reg [16:0] load_addr=0;
    reg [15:0] load_data=0;
    wire ready,blocked,active,pending,load_fault,select_fault,irq_fault;
    wire [3:0] pages;
    wire [2:0] selected;
    wire [16:0] written,verified;
    wire [15:0] selector,instr,ma,mo;
    wire [14:0] pc;
    wire mw,valid,retire,accept,returned,context_valid,forwarded;
    reg [15:0] mem[0:16383],fixture[0:TOTAL-1];
    reg [1023:0] path;
    integer checks=0,accepts=0,returns=0,retires=0;
    reg enable_irq=0;
    // Interrupt during retirement in the final, high-address physical page.
    wire irq_request=enable_irq&&selected==7&&pc==15'h6002&&accepts==0;
    wire [15:0] mem_in=ma==SEL?selector:(ma<16384?mem[ma[13:0]]:16'd0);
    atlas_instruction_overlay #(.MAX_PAGES(8)) dut(
        .clk(clk),.rst(rst),.cpu_reset(cpu_reset),.hack_plus(1'b1),
        .host_hold(host_hold),.load_cmd(cmd),.load_pages(load_pages),
        .load_addr(load_addr),.load_data(load_data),.image_ready(ready),
        .cpu_blocked(blocked),.load_active(active),.verify_pending(pending),
        .loader_fault(load_fault),.written_words(written),.verified_words(verified),
        .verified_read_data(),.published_pages(pages),.pc(pc),.instruction(instr),
        .selector_write(mw&&ma==SEL),.selector_wdata(mo),.selector_rdata(selector),
        .selected_page(selected),.selector_fault(select_fault),.irq_context_valid(context_valid),
        .irq_request(irq_request),.irq_vector(15'h100),.irq_forward(forwarded),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
        .clk(clk),.rst(rst||cpu_reset||blocked),.hold(hold),.instruction(instr),.mem_in(mem_in),
        .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(valid),
        .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),
        .irq_mode(1'b1),.irq_valid(forwarded),.irq_vector(15'h100),.irq_accept(accept),
        .irq_return_request(mw&&ma==RET&&mo[0]),.irq_return_commit(returned),
        .irq_context_valid(context_valid));
    task ck(input logic ok,input string msg);
        checks=checks+1;
        if(ok!==1'b1)$fatal(1,"%s pc=%h sel=%d ready=%b written=%h verified=%h",msg,pc,selected,ready,written,verified);
    endtask
    always @(posedge clk)begin
        if(mw&&ma<16384)mem[ma[13:0]]<=mo;
        if(accept)accepts=accepts+1;
        if(returned)returns=returns+1;
        if(retire)begin
            retires=retires+1;
            ck(ready&&!blocked,"retirement requires publication");
            ck(instr===fixture[pc+(pc>=15'h6000 ? 8192*selected : 0)],"exact instruction on every retirement");
        end
    end
    task command(input [4:0] c,input [3:0] n,input [16:0] a,input [15:0] d);
        @(negedge clk);cmd=c;load_pages=n;load_addr=a;load_data=d;
        @(posedge clk);#1;
    endtask
    task await_valid_pc(input [14:0] want);
        integer waited;
        waited=0;
        while(!(valid&&pc==want))begin
            @(negedge clk);#1;waited=waited+1;
            if(waited>2000)$fatal(1,"PC timeout target %h actual %h",want,pc);
        end
    endtask
    initial begin
        if(!$value$plusargs("fixture=%s",path))$fatal(1,"fixture required");
        $readmemh(path,fixture);
        for(integer i=0;i<16384;i=i+1)mem[i]=0;
        repeat(3)@(negedge clk);rst=0;
        command(1,8,0,0);ck(active&&!ready&&blocked,"begin");
        for(integer i=0;i<TOTAL;i=i+1)begin
            command(2,0,i,fixture[i]);
            ck(active&&written==i+1,"full 17-bit write");
        end
        for(integer i=0;i<TOTAL;i=i+1)begin
            command(4,0,i,fixture[i]);ck(pending&&verified==i,"pending");
            command(0,0,0,0);ck(active&&!pending&&verified==i+1,"verify");
        end
        command(8,0,0,0);ck(ready&&blocked&&pages==8,"published");
        @(negedge clk);cmd=0;host_hold=0;enable_irq=1;
        // Final common gate's selector store at logical 0xe3.
        await_valid_pc(15'h00e3);hold=1;#1;
        repeat(5)begin @(posedge clk);#1;ck(!mw&&!retire&&selected==6&&pc==15'h00e3,"stalled bank7 selector does not commit");end
        @(negedge clk);hold=0;#1;ck(mw&&ma==SEL&&mo==7,"bank7 retiring selector");
        @(posedge clk);#1;ck(selected==7,"bank7 selected");
        await_valid_pc(15'h7fff);
        for(integer i=0;i<8;i=i+1)ck(mem[16+i]==100+i,"all eight physical pages executed");
        ck(mem[32]==7&&mem[33]==1&&accepts==1&&returns==1&&!context_valid,"common IRQ preserved page7 and returned");
        ck(selected==7&&!select_fault&&!irq_fault&&instr==16'h7373,"high final physical word");
        @(posedge clk);#1;ck(pc==0&&cpu.reg_a==16'h7373&&selected==7,"PC wraps but bank remains");
        @(negedge clk);cpu_reset=1;enable_irq=0;
        @(posedge clk);#1;ck(pc==0&&ready&&pages==8&&selected==0,"warm CPU reset");
        @(negedge clk);rst=1;@(posedge clk);#1;ck(!ready&&blocked&&pages==0,"board reset");
        $display("PASS eight-bank actual CPU %0d checks, %0d retires, %0d IRQ entries and returns",checks,retires,accepts);
        $finish;
    end
    initial begin #10000000;$fatal(1,"CPU8 timeout");end
endmodule

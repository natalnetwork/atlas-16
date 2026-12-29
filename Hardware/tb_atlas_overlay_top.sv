// Logical top integration: no physical MMIO or board/HPS bridge binding.
// The held loader is driven only through explicit experimental test ports.
`timescale 1ns/1ps
module tb_atlas_overlay_top #(parameter integer INVALID_FIXTURE=0);
    logic clk=0;always #10 clk=~clk;
    logic [1:0] key=2'b10;logic [3:0] sw=1;
    logic [4:0] ha=0;logic [31:0] hd=0;logic hw=0;
    logic hold=1;logic [4:0] cmd=0;logic [2:0] load_pages=3;
    logic [15:0] addr=0,data=0;
    wire ready,blocked,active,verify_pending,loader_fault,selector_fault,irq_fault,trap;
    wire [15:0] written,verified;wire [2:0] pages;wire [1:0] selected;
    tri [15:0] dq;
    atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_SELECTOR_FIXTURE(INVALID_FIXTURE?16'h6480:16'h64a0)) dut(
        .CLOCK_50(clk),.KEY(key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_DQ(dq),.HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),
        .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(cmd),.OVERLAY_LOAD_PAGES(load_pages),
        .OVERLAY_LOAD_ADDR(addr),.OVERLAY_LOAD_DATA(data),.OVERLAY_IMAGE_READY(ready),
        .OVERLAY_CPU_BLOCKED(blocked),.OVERLAY_LOAD_ACTIVE(active),.OVERLAY_VERIFY_PENDING(verify_pending),
        .OVERLAY_LOADER_FAULT(loader_fault),.OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),
        .OVERLAY_PUBLISHED_PAGES(pages),.OVERLAY_SELECTED_PAGE(selected),
        .OVERLAY_SELECTOR_FAULT(selector_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(trap));
    localparam integer WORDS=49152;
    logic [15:0] rom[0:WORDS-1];
    integer checks=0,retired=0,entries=0,returns=0,selector_attempts=0,j,base_entries;
    reg[1023:0] fixture;
    task ck(input logic cond,input string msg);
        begin checks=checks+1;if(cond!==1'b1)$fatal(1,"%s PC=%h bank=%d ready=%d trap=%d",msg,dut.cpu_pc,selected,ready,trap);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task loader(input logic[4:0] c,input logic[15:0] a,w);
        begin @(negedge clk);cmd=c;addr=a;data=w;tick;end
    endtask
    task host(input logic[4:0] a,input logic[31:0] w);
        begin @(negedge clk);ha=a;hd=w;hw=1;tick;@(negedge clk);hw=0;end
    endtask
    task board(input logic plus);
        begin @(negedge clk);key[0]=0;sw[0]=plus;cmd=0;hold=1;repeat(4)tick;
            @(negedge clk);key[0]=1;repeat(8)tick;
            ck(dut.hack_plus==plus&&!dut.rst&&blocked&&!ready,"board reset and overlay held");end
    endtask
    task load_full(input logic corrupt);
        begin
            loader(1,0,0);ck(active&&!ready&&blocked,"begin");
            for(j=0;j<WORDS;j=j+1)begin
                loader(2,j,rom[j]);ck(written==j+1&&!ready&&blocked,"stage");
            end
            for(j=0;j<WORDS;j=j+1)begin
                loader(4,j,rom[j]^(corrupt&&j==WORDS-1?16'h0001:16'h0000));
                ck(verify_pending&&!ready&&blocked,"verify issue");
                loader(0,0,0);
                if(corrupt&&j==WORDS-1)ck(loader_fault&&!active&&!ready&&blocked,"bad echo revoked");
                else ck(verified==j+1&&!ready&&blocked,"verify echo");
            end
            if(!corrupt)begin loader(8,0,0);ck(ready&&blocked&&!active&&pages==3&&!loader_fault,"publish");end
            loader(0,0,0);
        end
    endtask
    task wait_resumed;
        integer n;
        begin n=0;while((dut.ram_inst.ram[24]!==16'd1||selected!=2||blocked)&&n<80000)begin tick;n=n+1;end
              ck(n<80000&&selected==2&&!blocked&&!trap,"timer ISR returned to page 2");
              ck(dut.ram_inst.ram[16]==101&&dut.ram_inst.ram[17]==202&&dut.ram_inst.ram[18]==303,"all page signatures");
              ck(dut.ram_inst.ram[20]==0&&dut.ram_inst.ram[21]==1&&dut.ram_inst.ram[22]==2,"selector readback all pages");
              ck(dut.ram_inst.ram[23]==1,"one native timer IRQ");end
    endtask
    always @(posedge clk)begin
        if(blocked)ck(!dut.cpu_retire&&!dut.cpu_mem_write,"held CPU does not retire or store");
        if(dut.cpu_retire)begin
            retired=retired+1;
            ck(ready&&dut.cpu_instruction===rom[dut.cpu_pc+(dut.cpu_pc>=24576?8192*selected:0)],"exact linked synchronous fetch");
            if(dut.cpu_mem_write&&dut.cpu_mem_addr==16'h64a0)begin
                selector_attempts=selector_attempts+1;
                ck(!dut.per_write&&!dut.bank_owned,"selector does not leak into data/MMIO writes");
            end
            if(dut.cpu_irq_accept)begin entries=entries+1;ck(dut.irq_vector<24576&&selected==2,"IRQ entry from page2 to common");end
            if(dut.cpu_irq_return_commit)begin returns=returns+1;ck(selected==2,"IRQ returns preserving bank");end
        end
    end
    initial begin
        if(!$value$plusargs("fixture=%s",fixture))$fatal;
        $readmemh(fixture,rom);
        repeat(5)tick;board(1);
        if(INVALID_FIXTURE)begin
            loader(1,0,0);repeat(4)tick;
            ck(loader_fault&&!active&&!ready&&blocked&&!dut.overlay_selector_access,"colliding fixture cannot select or publish");
            @(negedge clk);hold=0;cmd=0;repeat(20)tick;
            ck(blocked&&retired==0,"invalid selector profile never runs");
            $display("PASS invalid selector fixture isolated %0d checks",checks);$finish;
        end
        loader(1,0,0);loader(2,0,rom[0]);@(negedge clk);hold=0;cmd=0;repeat(4)tick;
        ck(loader_fault&&!active&&!ready&&blocked,"early release fails closed");
        @(negedge clk);hold=1;load_full(1);load_full(0);
        @(negedge clk);hold=0;cmd=0;wait_resumed();
        ck(entries==1&&returns==1,"precise one IRQ");
        // Legacy LW writes cannot overwrite or reset the opt-in instruction store.
        host(2,0);host(3,32'hdead);host(0,2);repeat(10)tick;
        ck(ready&&!blocked&&!trap&&selected==2,"legacy ROM command isolated");
        loader(1,0,0);loader(0,0,0);ck(loader_fault&&ready&&!blocked&&selected==2,"live overlay command ignored without revoking published image");
        base_entries=entries;
        host(5,2); // high-vector attempt via actual guest code
        repeat(2000)tick;
        ck(irq_fault&&trap&&blocked&&entries==base_entries,"noncommon IRQ vector trapped, never accepted");
        host(5,0);
        @(negedge clk);hold=1;repeat(4)tick;ck(!trap&&ready&&selected==0,"explicit held recovery, image retained");
        @(negedge clk);hold=0;wait_resumed();
        host(5,1);repeat(100)tick;
        ck(selector_fault&&trap&&blocked,"overlay code cannot select page; trap");
        board(0);@(negedge clk);hold=0;repeat(5)tick;ck(blocked&&!ready,"Classic mode unavailable in experimental banked profile");
        ck(selector_attempts>=7,"actual gate and rejected selector bus writes");
        $display("PASS logical full top overlay %0d checks, %0d retires, %0d IRQ entries/%0d returns, %0d selector attempts",checks,retired,entries,returns,selector_attempts);
        $finish;
    end
endmodule

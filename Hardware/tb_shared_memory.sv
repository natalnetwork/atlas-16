// Real CPU/ROM/bridge/bank/arbiter, with a competing DMA-like test master.
// Simulation-only sparse word storage; no physical SDRAM/CDC assumptions.
`timescale 1ns/1ps
module tb_shared_memory;
    reg clk=0; always #5 clk=~clk;
    reg rst=1,cpu_rst=1;
    reg [14:0] ra=0;
    reg [15:0] rw=0;
    reg rwe=0;
    wire [14:0] pc;
    wire [15:0] inst,addr,alu,bin;
    wire hold,owned,fault,iv,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se;
    wire [15:0] qa,qd,sd;
    wire cv,cr,cw,cv_rsp,cr_rsp,ce;
    wire [25:0] ca;
    wire [15:0] cd,cp;
    reg dv=0,dw=0,dr_rsp=0;
    reg [25:0] da=0;
    reg [15:0] dd=0;
    wire dr,dv_rsp,de;
    wire [15:0] dp;
    wire mv,mr,mw,rv,rr,re,refresh_block;
    wire [25:0] ma;
    wire [15:0] md,rd;
    reg allow_service=1,inject_error=0;
    integer checks=0,cpu_ops=0,dma_ops=0,refresh_stalls=0,retired=0,backend_ops=0;
    hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(ra),.wr_data(rw),.wr_en(rwe));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),.hold(hold),
        .instruction(inst),.mem_in(owned?bin:16'h0),.mem_out(alu),.mem_addr(addr),
        .mem_write(legacy_we),.instruction_valid(iv),.mem_read_intent(ri),
        .mem_write_intent(wi),.retire(retire),.pc(pc));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
        .instruction_valid(iv),.mem_read_intent(ri),.mem_write_intent(wi),
        .mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bin),.fault(fault),
        .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
        .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window bank(.clk(clk),.rst(rst),.hack_plus(1'b1),
        .cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
        .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
        .mem_req_valid(cv),.mem_req_ready(cr),.mem_req_addr(ca),.mem_req_write(cw),.mem_req_wdata(cd),
        .mem_rsp_valid(cv_rsp),.mem_rsp_ready(cr_rsp),.mem_rsp_rdata(cp),.mem_rsp_error(ce));
    atlas_mem_arbiter #(.MASTERS(2)) arb(.clk(clk),.rst(rst),
        .req_valid({dv,cv}),.req_ready({dr,cr}),.req_addr({da,ca}),.req_write({dw,cw}),.req_wdata({dd,cd}),
        .rsp_valid({dv_rsp,cv_rsp}),.rsp_ready({dr_rsp,cr_rsp}),.rsp_rdata({dp,cp}),.rsp_error({de,ce}),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
    atlas_sparse_memory #(.SLOTS(6),.LATENCY(3),.REFRESH_PERIOD(11),.REFRESH_CYCLES(3)) mem(
        .clk(clk),.rst(rst),.allow_service(allow_service),.inject_error(inject_error),
        .req_valid(mv),.req_ready(mr),.req_addr(ma),.req_write(mw),.req_wdata(md),
        .rsp_valid(rv),.rsp_ready(rr),.rsp_rdata(rd),.rsp_error(re),.refresh_block(refresh_block));
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s PC=%h D=%h",msg,pc,cpu.reg_d); end
    endtask
    always @(posedge clk) if(!rst) begin
        if(cv&&cr) cpu_ops<=cpu_ops+1;
        if(dv&&dr) dma_ops<=dma_ops+1;
        if(mv&&mr) backend_ops<=backend_ops+1;
        if(mv&&refresh_block) begin
            ck(!mr,"refresh-like block denies acceptance"); refresh_stalls<=refresh_stalls+1;
        end
        if(hold) ck(!retire && !legacy_we,"held CPU does not retire");
        if(retire) retired<=retired+1;
        ck(!(dv_rsp&&cv_rsp),"one owner");
    end
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    task load(input [14:0] a,input [15:0] w);
        begin ra=a; rw=w; rwe=1; tick; rwe=0; end
    endtask
    task wait_pc(input [14:0] p);
        integer n; begin n=0; while(pc!==p && n<300) begin tick; n=n+1; end ck(pc===p,"PC timeout"); end
    endtask
    task dma_start(input [25:0] a,input logic w,input [15:0] d);
        integer n; begin
            da=a; dw=w; dd=d; dv=1; #1;
            n=0; while(!dr && n<300) begin tick; n=n+1; end
            ck(dr,"DMA request accepted"); tick; dv=0;
        end
    endtask
    task dma_finish(input [15:0] expected,input logic err,input integer delay_cycles);
        integer n; begin
            n=0; while(!dv_rsp && n<300) begin tick; n=n+1; end
            ck(dv_rsp && dp===expected && de===err,"DMA result");
            repeat(delay_cycles) begin tick; ck(dv_rsp && dp===expected && de===err,"stalled DMA result"); end
            dr_rsp=1; tick; dr_rsp=0; ck(!dv_rsp,"DMA result consumed");
        end
    endtask
    task dma(input [25:0] a,input logic w,input [15:0] d,input [15:0] expected,input logic err);
        begin dma_start(a,w,d); dma_finish(expected,err,2); end
    endtask
    task board_reset;
        begin rst=1; cpu_rst=1; #1; ck(!mr&&!rv&&!dr&&!dv_rsp,"shared reset gates handshakes");
            tick; dv=0; dr_rsp=0; rst=0; end
    endtask
    integer n,c0,d0,b0;
    initial begin
        board_reset;
        // Same low address bits, different banks, full 26-bit boundaries.
        dma(0,0,0,0,0); // unwritten fixture words deterministic zero
        dma(0,1,16'h002a,0,0);
        dma(26'h3ffffff,1,16'h8001,0,0);
        dma(26'h123000,1,16'd21,0,0);
        dma(26'h124000,1,16'hbeef,0,0);
        dma(0,0,0,16'h002a,0);
        dma(26'h3ffffff,0,0,16'h8001,0);
        dma(26'h124000,0,0,16'hbeef,0);
        dma(26'h123000,0,0,21,0);
        // CPU does RMW. Insert a competing DMA write after its read request has
        // been accepted but before it can offer the dependent write.
        load(0,16'h0123); load(1,16'hec10);
        load(2,16'h6430); load(3,16'he308);
        load(4,16'h7000); load(5,16'hfdd8); // MD=M+1
        load(6,16'h0006); load(7,16'hea87);
        c0=cpu_ops; d0=dma_ops; cpu_rst=0;
        n=0; while(!(cv&&cr) && n<300) begin tick; n=n+1; end
        ck(cv&&cr&&!cw&&ca==26'h123000,"CPU RMW read grant");
        tick;
        dma_start(26'h123000,1,100);
        dma_finish(0,0,4);
        wait_pc(6);
        ck(cpu.reg_d==22 && !fault && cpu_ops==c0+2 && dma_ops==d0+1,"CPU RMW old read, not atomic against DMA");
        dma(26'h123000,0,0,22,0); // CPU write overwrote intervening DMA value
        // Make next CPU read an address written by DMA. CPU-only reset
        // preserves the bank register and shared storage.
        cpu_rst=1; tick;
        load(0,16'h7000); load(1,16'hfc10); load(2,16'h0002); load(3,16'hea87);
        dma(26'h123000,1,16'h4567,0,0);
        cpu_rst=0; wait_pc(2); ck(cpu.reg_d==16'h4567,"CPU sees DMA update");
        cpu_rst=1; tick;
        // CPU-only reset during a pending RMW read with DMA waiting behind
        // the CPU. The new program must not consume the stale read or issue
        // its dependent write; DMA still completes on the same arbiter.
        load(0,16'h7000); load(1,16'hfdc8);
        allow_service=0; c0=cpu_ops; b0=backend_ops; cpu_rst=0;
        n=0; while(backend_ops==b0 && n<300) begin tick; n=n+1; end
        ck(backend_ops==b0+1 && hold && pc==1,"CPU read pending in sparse backend");
        cpu_rst=1; tick;
        load(0,16'h0009); load(1,16'hec10); load(2,16'h0002); load(3,16'hea87);
        da=26'h123000; dw=0; dd=0; dv=1; cpu_rst=0;
        repeat(5) begin tick; ck(pc==0 && hold && !dr,"drain holds new CPU and competing master"); end
        allow_service=1;
        dma_start(26'h123000,0,0); dma_finish(16'h4567,0,2);
        wait_pc(2); ck(cpu.reg_d==9 && cpu_ops==c0+1 && !fault,"discarded read did not launch RMW write");
        cpu_rst=1; tick;
        // Actual CPU maximum bank and offset (26'h3ffffff), no high-tag alias.
        load(0,16'h3fff); load(1,16'hec10);
        load(2,16'h6430); load(3,16'he308);
        load(4,16'h7fff); load(5,16'hfc10);
        load(6,16'h0006); load(7,16'hea87);
        cpu_rst=0; wait_pc(6); ck(cpu.reg_d==16'h8001,"CPU reaches maximum word address");
        cpu_rst=1; tick;
        // Shared reset does not clear committed data or change tags.
        board_reset;
        dma(26'h123000,0,0,16'h4567,0);
        dma(26'h3ffffff,0,0,16'h8001,0);
        // Explicit error injection must not mutate stored state.
        inject_error=1; dma(26'h123000,1,16'h9999,0,1);
        inject_error=0; dma(26'h123000,0,0,16'h4567,0);
        // Reset prior to model completion cancels uncommitted write.
        allow_service=0; b0=backend_ops;
        dma_start(26'h123000,1,16'habcd);
        n=0; while(backend_ops==b0 && n<300) begin tick; n=n+1; end
        ck(backend_ops==b0+1,"write accepted by model");
        repeat(5) tick; ck(!dv_rsp,"pending service");
        board_reset; allow_service=1; dma(26'h123000,0,0,16'h4567,0);
        // Reset after model completion but before owner accepts: committed
        // data persists, stale completion vanishes.
        dma_start(26'h123000,1,16'h2222);
        n=0; while(!dv_rsp && n<300) begin tick; n=n+1; end
        ck(dv_rsp&&!de,"write committed awaiting owner");
        board_reset; dma(26'h123000,0,0,16'h2222,0);
        // Capacity exhaustion is a model error, never alias/fake success.
        dma(26'h000001,1,1,0,0); dma(26'h000002,1,2,0,0);
        dma(26'h000003,1,3,0,1);
        dma(0,0,0,16'h002a,0); dma(26'h000003,0,0,0,0);
        dma(26'h000001,1,16'h7777,0,0);
        dma(26'h000001,0,0,16'h7777,0);
        ck(refresh_stalls>0,"refresh-like request stall exercised");
        $display("PASS shared memory %0d checks, CPU %0d DMA %0d backend %0d requests, %0d refresh stalls",
            checks,cpu_ops,dma_ops,backend_ops,refresh_stalls); $finish;
    end
    initial begin #1000000; $fatal(1,"shared memory timeout"); end
endmodule

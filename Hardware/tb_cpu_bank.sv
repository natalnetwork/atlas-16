// Real synchronous ROM, stallable CPU, bridge, bank adapter and delayed
// two-word memory fixture. No external SDRAM electrical/timing assumptions.
`timescale 1ns/1ps
module tb_cpu_bank;
    logic clk=0; always #5 clk=~clk;
    logic rst=1, cpu_rst=1, plus=1;
    logic [14:0] pc, rom_addr=0;
    logic [15:0] inst, addr, alu, bank_data, rom_data=0;
    logic rom_we=0, hold, owned, fault, valid, ri, wi, retire, legacy_we;
    logic qv, qr, qw, sv, sr, se;
    logic [15:0] qa, qd, sd;
    logic mv, mr, mw, rv, rr, re;
    logic [25:0] ma;
    logic [15:0] md, rd;
    logic allow_req=1, allow_rsp=1, inject_error=0;
    logic pending=0, saved_write, saved_error;
    logic [25:0] saved_addr;
    logic [15:0] saved_data;
    logic [15:0] cell0=16'h55aa, cell1=16'h77bb;
    integer reads=0, writes=0, checks=0, retired=0, localwrites=0;
    hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),
        .wr_addr(rom_addr),.wr_data(rom_data),.wr_en(rom_we));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),
        .hold(hold),.instruction(inst),.mem_in(owned?bank_data:16'h0),
        .mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),
        .mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(plus),
        .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),
        .mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
        .bank_mem_in(bank_data),.fault(fault),
        .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
        .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window bank(.clk(clk),.rst(rst),.hack_plus(plus),
        .cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),
        .cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),
        .cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),
        .mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),
        .mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
    assign mr=allow_req && !pending && !rv;
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s pc=%h A=%h D=%h",msg,pc,cpu.reg_a,cpu.reg_d); end
    endtask
    always @(posedge clk) begin
        if(rst) begin pending<=0; rv<=0; rd<=0; re<=0; end
        else begin
            if(mv && mr) begin
                ck(ma==26'h123000 || ma==26'h123001,"backend address");
                pending<=1; saved_addr<=ma; saved_write<=mw;
                saved_data<=md; saved_error<=inject_error;
                if(mw) writes<=writes+1; else reads<=reads+1;
            end
            if(pending && allow_rsp) begin
                pending<=0; rv<=1; re<=saved_error;
                rd<=saved_addr==26'h123000 ? cell0 : cell1;
                if(saved_write && !saved_error)
                    if(saved_addr==26'h123000) cell0<=saved_data; else cell1<=saved_data;
            end
            if(rv && rr) rv<=0;
        end
        if(retire) retired<=retired+1;
        // Contract for top: suppress legacy write to memory/MMIO when bridge owns it.
        if(legacy_we && !owned) localwrites<=localwrites+1;
        if(hold) ck(!retire && !legacy_we,"no retirement during hold");
    end
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    task load(input [14:0] a,input [15:0] w);
        begin rom_addr=a; rom_data=w; rom_we=1; tick; rom_we=0; end
    endtask
    task wait_pc(input [14:0] p);
        integer i; begin i=0; while(pc!==p && i<200) begin tick; i=i+1; end ck(pc===p,"PC timeout"); end
    endtask
    task wait_pending;
        integer i; begin i=0; while(!pending && i<100) begin tick; i=i+1; end ck(pending,"backend pending timeout"); end
    endtask
    task reset_board;
        begin rst=1; cpu_rst=1; tick; rst=0; end
    endtask
    // Program: bank 0x123; store 42, RMW with all destinations+jump,
    // then read it back. The jump and write must use old A=0x7000.
    task program_normal;
        begin
            load(0,16'h0123); load(1,16'hec10); // D=A
            load(2,16'h6430); load(3,16'he308); // M=D
            load(4,16'h002a); load(5,16'hec10);
            load(6,16'h7000); load(7,16'he308);
            load(8,16'hec10); // D=A: no M request despite A=7000
            load(9,16'hfdff); // AMD=M+1;JMP (0x7000)
            load(15'h7000,16'h7000); load(15'h7001,16'hfc10); // D=M
            load(15'h7002,16'h0001); load(15'h7003,16'he308); // normal RAM write
            load(15'h7004,16'h7004); load(15'h7005,16'hea87);
        end
    endtask
    integer n,r0,w0,c0;
    initial begin
        tick; rst=0; program_normal; cpu_rst=0;
        allow_req=0; wait_pc(7); repeat(8) tick;
        ck(pc==7 && hold && writes==0,"write stalled");
        allow_req=1; wait_pc(15'h7000);
        ck(cpu.reg_a==43 && cpu.reg_d==43 && cell0==43,"RMW old A and jump");
        ck(reads==1 && writes==2,"exact write/RMW request counts");
        wait_pc(15'h7004);
        ck(cpu.reg_d==43 && reads==2 && writes==2 && localwrites==1,"readback and normal write");
        // CPU-only reset with a pending read: response drained, no stale retirement
        // or write. Reload ROM while reset, keeping adapter/bank state.
        cpu_rst=1; tick;
        load(0,16'h7001); load(1,16'hfdc8); // M=M+1
        load(2,16'h0002); load(3,16'hea87);
        allow_rsp=0; cpu_rst=0; wait_pending;
        r0=reads; w0=writes; cpu_rst=1; tick;
        load(0,16'h0007); load(1,16'hec10);
        load(2,16'h0002); load(3,16'hea87);
        cpu_rst=0; repeat(6) tick;
        ck(pc==0 && hold && writes==w0,"reset drains old read, blocks fetch");
        allow_rsp=1; wait_pc(2);
        ck(cpu.reg_d==7 && reads==r0 && writes==w0 && cell1==16'h77bb,"old read discarded");
        // CPU-only reset during an accepted write; physical effects not rolled back.
        cpu_rst=1; tick; load(0,16'h7001); load(1,16'hefc8); // M=1
        allow_rsp=0; cpu_rst=0; wait_pending;
        w0=writes; cpu_rst=1; tick;
        load(0,16'h0008); load(1,16'hec10); load(2,16'h0002);
        cpu_rst=0; repeat(5) tick; ck(pc==0 && hold,"write drain blocks");
        allow_rsp=1; wait_pc(2);
        ck(cell1==1 && writes==w0 && cpu.reg_d==8,"accepted write completes once");
        // Error on read must fail-stop, with no RMW write or retirement.
        cpu_rst=1; tick; load(0,16'h7000); load(1,16'hfdc8);
        inject_error=1; cpu_rst=0; w0=writes; wait_pending;
        repeat(15) tick; ck(fault && hold && pc==1 && writes==w0,"failed read fail-stop");
        inject_error=0; cpu_rst=1; tick;
        load(0,16'h0009); load(1,16'hec10); cpu_rst=0; wait_pc(2);
        ck(!fault && cpu.reg_d==9,"reset recovers fault");
        // Reset while backend request offered but not yet accepted:
        // valid/payload remain stable, response must be drained even after
        // loader has released reset; the old write is never launched.
        cpu_rst=1; tick; load(0,16'h7000); load(1,16'hfdc8);
        allow_req=0; cpu_rst=0; wait_pc(1);
        n=0; while(!mv && n<100) begin tick; n=n+1; end
        ck(mv && !mw && ma==26'h123000,"offered read");
        r0=reads; w0=writes; cpu_rst=1; tick;
        load(0,16'h000b); load(1,16'hec10); load(2,16'h0002);
        cpu_rst=0;
        repeat(7) begin tick; ck(mv && !mw && ma==26'h123000 && hold && pc==0,"stable stale read request"); end
        allow_req=1; wait_pc(2);
        ck(reads==r0+1 && writes==w0 && cpu.reg_d==11,"drain before restarted instruction");
        // Failed write must not retire or mutate the fixture data.
        cpu_rst=1; tick; load(0,16'h7001); load(1,16'hefc8);
        inject_error=1; allow_rsp=0; cpu_rst=0; wait_pending;
        c0=retired; allow_rsp=1; repeat(12) tick;
        ck(fault && pc==1 && retired==c0 && cell1==1,"write error fail-stop");
        // Reset shared board with pending operation cancels both endpoints.
        inject_error=0; reset_board;
        plus=1; program_normal; cpu_rst=0; allow_rsp=0;
        wait_pending; reset_board; ck(!pending && !rv && !fault,"shared reset cancels endpoints");
        // Reprogram BANK_CTRL with WP bit, read it, suppress store but
        // retain architectural ALU result of protected RMW.
        load(0,16'h4123); load(1,16'hec10); load(2,16'h6430);
        load(3,16'he308); load(4,16'hfc10); load(5,16'h7000);
        load(6,16'hfdD8); // MD=M+1
        load(7,16'h7000); load(8,16'hfc10);
        load(9,16'h0009); load(10,16'hea87);
        allow_rsp=1; cpu_rst=0; r0=reads; w0=writes; wait_pc(5);
        ck(cpu.reg_d==16'h4123,"bank control readback");
        wait_pc(7); ck(cpu.reg_d==44 && cell0==43,"WP RMW returns ALU result");
        wait_pc(9); ck(cpu.reg_d==43 && reads==r0+2 && writes==w0,"WP suppresses physical write");
        // Mode switch only during shared board reset, classic bypasses adapter.
        reset_board; plus=0; load(0,16'h7000); load(1,16'hfc10);
        load(2,16'hefc8); load(3,16'h0003); load(4,16'hea87);
        r0=reads; w0=writes; cpu_rst=0; wait_pc(3);
        ck(cpu.reg_d==0 && reads==r0 && writes==w0 && !fault && !hold,"classic bypass");
        $display("PASS CPU-bank integration %0d checks, %0d reads %0d writes",checks,reads,writes);
        $finish;
    end
    initial begin #100000; $fatal(1,"timeout"); end
endmodule

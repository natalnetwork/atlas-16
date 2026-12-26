// Independent CPU IRQ architecture trace; actual instruction encodings,
// old-A M writes, post-retirement context, taken jump, hold and PC wrap.
`timescale 1ns/1ps
module tb_hack_irq_cpu #(parameter integer SYNC=1);
    reg clk=0,rst=1,hold=0,irq_mode=1,irq_valid=0;
    always #10 clk=~clk;
    reg [14:0] irq_vector=15'h100;
    reg [15:0] rom[0:32767],mem[0:32767];
    reg [15:0] rom_q=0;
    wire [14:0] pc;
    wire [15:0] instr=SYNC ? rom_q : rom[pc];
    wire [15:0] ma,mo;
    wire mw,valid,retire,accept,return_commit,context_valid;
    wire return_request=mw&&ma==16'h6475&&mo[0];
    always @(posedge clk) begin
        if(SYNC)rom_q<=rom[pc];
        if(mw)mem[ma[14:0]]<=mo;
    end
    hack_cpu #(.SYNC_ROM(SYNC),.STALLABLE(1),.IRQ_EXT(1)) dut(.clk(clk),.rst(rst),.hold(hold),
        .instruction(instr),.mem_in(mem[ma[14:0]]),.mem_out(mo),.mem_addr(ma),.mem_write(mw),
        .instruction_valid(valid),.mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),
        .irq_mode(irq_mode),.irq_valid(irq_valid),.irq_vector(irq_vector),.irq_accept(accept),
        .irq_return_request(return_request),.irq_return_commit(return_commit),.irq_context_valid(context_valid));
    integer checks=0,write_count=0,accept_count=0,ret_count=0;
    always @(posedge clk) begin
        if(mw)write_count=write_count+1;
        if(accept)accept_count=accept_count+1;
        if(return_commit)ret_count=ret_count+1;
    end
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s PC=%h A=%h D=%h sync=%0d",msg,pc,dut.reg_a,dut.reg_d,SYNC);end
    endtask
    task next_execute;
        begin if(clk!==0)@(negedge clk);#1;while(!valid)begin @(negedge clk);#1;end end
    endtask
    task step(input [14:0] next_pc,input [15:0] a,d);
        begin next_execute;ck(retire,"retirement is valid");
            @(posedge clk);#1;ck(pc===next_pc&&dut.reg_a===a&&dut.reg_d===d,"architectural next state");end
    endtask
    task reset;
        begin @(negedge clk);rst=1;irq_valid=0;hold=0;repeat(3)@(negedge clk);rst=0;end
    endtask
    initial begin
        rom[0]=16'h1234; // @1234
        rom[1]=16'hec10; // D=A
        rom[2]=16'h0042; // @42
        rom[3]=16'he7ff; // AMD=D+1;JMP (old A destination)
        rom[16'h42]=16'h7fff; // @32767
        rom[16'h43]=16'hea87; // 0;JMP (A)
        rom[16'h7fff]=16'h0005; // @5; next PC wraps to zero
        rom[16'h100]=16'h0007; // handler @7
        rom[16'h101]=16'hec10; // D=A
        rom[16'h102]=16'h6475; // IRQ_RETURN
        rom[16'h103]=16'hefc8; // M=1
        mem[16'h42]=0;mem[16'h6475]=0;
        repeat(3)@(negedge clk);rst=0;
        step(1,16'h1234,0);step(2,16'h1234,16'h1234);step(3,16'h42,16'h1234);
        next_execute;hold=1;irq_valid=1;#1;
        repeat(5)begin @(posedge clk);#1;ck(!accept&&!mw&&!retire&&pc==3&&!context_valid,"IRQ waits unresolved operation");end
        @(negedge clk);hold=0;#1;
        ck(accept&&mw&&ma==16'h42&&mo==16'h1235,"retiring AMD and IRQ entry same edge");
        @(posedge clk);#1;ck(context_valid&&pc==16'h100&&dut.reg_a==16'h1235&&dut.reg_d==16'h1235,"handler post-retirement A/D");
        ck(mem[16'h42]==16'h1235&&write_count==1&&accept_count==1,"exact old-A store, one entry");
        // IRQ asserted throughout handler must not nest.
        step(16'h101,7,16'h1235);step(16'h102,7,7);step(16'h103,16'h6475,7);
        next_execute;ck(return_commit&&mw&&!accept,"return overrides handler next PC, writes only MMIO");
        @(posedge clk);#1;ck(!context_valid&&pc==16'h42&&dut.reg_a==16'h1235&&dut.reg_d==16'h1235,"return restores post-retire exact context");
        ck(ret_count==1&&accept_count==1&&mem[16'h6475]==1,"return once and no nested entry");
        // Stop request before next legitimate retirement.
        @(negedge clk);irq_valid=0;
        // Direct mode would have retired the next instruction if an extra
        // posedge occurred, so explicitly step from the current negedge.
        #1;while(!valid)begin @(negedge clk);#1;end
        @(posedge clk);#1;ck(pc==16'h43&&dut.reg_a==16'h7fff,"resumed instruction executes");
        step(16'h7fff,16'h7fff,16'h1235);
        next_execute;irq_valid=1;#1;ck(accept,"IRQ on PC-wrap A instruction");
        @(posedge clk);#1;ck(context_valid&&pc==16'h100&&dut.reg_a==5,"A instruction retires before entry");
        step(16'h101,7,16'h1235);step(16'h102,7,7);step(16'h103,16'h6475,7);
        next_execute;ck(return_commit,"second return");
        @(posedge clk);#1;ck(pc==0&&dut.reg_a==5&&dut.reg_d==16'h1235&&!context_valid,"wrap context restores PC0");
        reset;irq_mode=0;irq_valid=1;
        step(1,16'h1234,0);step(2,16'h1234,16'h1234);ck(!context_valid&&!accept,"Classic gate");
        // Re-enter Hack+ only after reset, then reset mid-handler.
        reset;irq_mode=1;irq_valid=1;next_execute;ck(accept,"new entry after reset");
        @(posedge clk);#1;ck(context_valid,"context present");
        reset;ck(!context_valid&&pc==0&&!return_commit,"reset cancels context");
        // Independent read/modify/write hold with M as ALU input. Data
        // resolves while stalled; captured post-retire result is based
        // on final M value, not the stale pre-hold operand.
        // Reset while changing program, then start fresh from PC0.
        @(negedge clk);rst=1;rom[0]=16'h0300;rom[1]=16'hfdff;mem[16'h300]=16'h1234;
        repeat(3)@(negedge clk);rst=0;
        step(1,16'h300,0);
        next_execute;hold=1;irq_valid=1;#1;
        repeat(3)begin @(posedge clk);#1;ck(!accept&&!mw&&!retire&&pc==1,"held M read/modify/write");end
        @(negedge clk);mem[16'h300]=16'hffff;hold=0;#1;
        ck(accept&&mw&&ma==16'h300&&mo==0,"resolved M data and old A write");
        @(posedge clk);#1;ck(pc==16'h100&&context_valid&&dut.reg_a==0&&dut.reg_d==0&&mem[16'h300]==0,"post-retire M RMW saved");
        step(16'h101,7,0);step(16'h102,7,7);step(16'h103,16'h6475,7);
        next_execute;ck(return_commit,"RMW return");
        @(posedge clk);#1;ck(pc==16'h300&&dut.reg_a==0&&dut.reg_d==0&&!context_valid,"RMW jump context restored exactly");
        $display("PASS CPU IRQ sync=%0d %0d checks",SYNC,checks);$finish;
    end
    initial begin #100000;$fatal(1,"CPU IRQ timeout");end
endmodule

// Abstract XSD command-bus monitor. No vendor SDRAM timing or I/O model.
// Commands sampled on rising logical controller clock edge.
`timescale 1ns/1ps
module tb_xsd_maintenance;
    reg clk=0,rst=1,traffic_busy=0,expect_fault=0;
    always #10 clk=~clk;
    wire ready,initialized,fault,maint;
    wire [2:0] cmd;
    wire chip;
    wire [12:0] addr;
    wire [1:0] bank;
    atlas_xsd_maintenance dut(.clk(clk),.rst(rst),.traffic_busy(traffic_busy),
        .traffic_allowed(ready),.initialized(initialized),.deadline_fault(fault),
        .maintenance_owner(maint),.cmd(cmd),.chip(chip),.addr(addr),.bank(bank));
    localparam [2:0] NOP=3'b111,PRE=3'b010,REF=3'b001,MRS=3'b000;
    integer tick=0,checks=0;
    integer init_step[0:1],prev_cmd[0:1],last_refresh[0:1],refresh_count[0:1];
    integer i;
    task ck(input logic ok,input string message);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s tick=%0d chip=%0d cmd=%b",message,tick,chip,cmd); end
    endtask
    always @(posedge clk) begin
        if(rst) begin
            tick=0;
            for(i=0;i<2;i=i+1) begin
                init_step[i]=0; prev_cmd[i]=-100; last_refresh[i]=-100; refresh_count[i]=0;
            end
            #1; ck(cmd==NOP&&!ready&&!initialized&&!fault,"reset benign");
        end else begin
            tick=tick+1;
            if(!expect_fault) ck(!fault,"no deadline fault with legal traffic");
            if(tick<=10000) ck(maint&&cmd==NOP&&addr[12:11]==2'b11&&!ready,"200us power-up NOP and DQM masked");
            if(traffic_busy) ck(!maint&&cmd==NOP,"no maintenance command during worker transaction");
            if(maint && cmd!=NOP) begin
                ck(tick>10000&&!ready&&!traffic_busy,"maintenance owns command and no request acceptance");
                ck(bank==0,"maintenance bank field clear");
                if(init_step[chip]<4) begin
                    case(init_step[chip])
                        0: ck(cmd==PRE && addr[10],"initial precharge all");
                        1: ck(cmd==REF && tick-prev_cmd[chip]>=2,"first refresh after tRP");
                        2: ck(cmd==REF && tick-prev_cmd[chip]>=4,"second refresh after tRFC");
                        3: ck(cmd==MRS && addr==13'h233 && tick-prev_cmd[chip]>=4,"BL8 CL3 single write MRS");
                    endcase
                    init_step[chip]=init_step[chip]+1;
                    if(cmd==REF) last_refresh[chip]=tick;
                end else begin
                    ck(initialized,"periodic maintenance after both chip init");
                    if(cmd==PRE) ck(addr[10],"periodic precharge all");
                    else begin
                        ck(cmd==REF && tick-prev_cmd[chip]>=2,"periodic refresh follows precharge");
                        ck(tick-last_refresh[chip]<=350,"per-chip refresh gap <= 350 cycles");
                        refresh_count[chip]=refresh_count[chip]+1; last_refresh[chip]=tick;
                    end
                end
                prev_cmd[chip]=tick;
            end
            if(ready) ck(initialized&&!fault&&!maint,"worker grant only in running epoch");
            if(initialized) ck(init_step[0]==4&&init_step[1]==4,"both chips initialized first");
        end
    end
    task reset;
        begin @(negedge clk); rst=1; traffic_busy=0; repeat(3) @(negedge clk); rst=0; end
    endtask
    initial begin
        reset;
        wait(ready);
        // Bounded busy runs cross the request cutoff, then yield to refresh.
        repeat(12) begin
            repeat(205) @(negedge clk);
            if(ready) begin
                traffic_busy=1;
                repeat(96) @(negedge clk);
                traffic_busy=0;
            end
            wait(ready);
        end
        // Start at the last permissible grant before the maintenance cutoff.
        // A full-length worker spanning that cutoff must still leave enough
        // margin for every chip's refresh deadline.
        wait(!ready); wait(ready);
        repeat(219) @(negedge clk);
        ck(ready,"last safe worker grant remains available");
        traffic_busy=1;
        repeat(96) @(negedge clk);
        traffic_busy=0;
        wait(ready);
        repeat(700) @(negedge clk);
        ck(refresh_count[0]>=6&&refresh_count[1]>=6&&!fault,"sustained periodic refresh both chips");
        // Invalid worker that never relinquishes ownership must not cause
        // an unsafe SDRAM command; deadline fault instead of bus collision.
        wait(ready); @(negedge clk); expect_fault=1; traffic_busy=1;
        repeat(400) @(negedge clk);
        ck(fault&&!ready&&!maint&&cmd==NOP,"overlong bus owner detected fail-stop");
        traffic_busy=0; repeat(10) @(negedge clk);
        ck(fault&&!ready&&cmd==NOP,"fault sticky until reset");
        reset; expect_fault=0; wait(ready); ck(!fault&&initialized,"full reinitialization after reset");
        $display("PASS XSD maintenance %0d checks, dual-chip init, refresh, timeout and reset",checks);
        $finish;
    end
    initial begin #1000000; $fatal(1,"timeout"); end
endmodule

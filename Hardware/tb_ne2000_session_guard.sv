`timescale 1ns/1ps
// Independent Python reference provides the complete cycle-by-cycle oracle.
module tb_ne2000_session_guard;
    logic clk=0,rst=0,quiesce=0,local_drained=0,peer_reset_confirmed=0,open_valid=0;
    logic [63:0] open_session=0,rx_session=0,tx_session=0,completion_session=0;
    wire open_ready,open_accepted,open_rejected,active;
    wire [63:0] active_session;
    wire rx_match,tx_match,completion_match;
    atlas_ne2000_session_guard dut(.*);
    always #5 clk=~clk;
    integer checks=0,rows,i,fd,n,opens=0,rejections=0,revocations=0;
    logic er,ea,ej,ev,ex,ey,ez;
    logic [63:0] eid;
    string vectors;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"cycle %0d check %0d: %s session=%h active=%b",i,checks,msg,active_session,active);
        checks=checks+1;
    endtask
    initial begin
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        fd=$fopen(vectors,"r");
        for(i=0;i<rows;i=i+1)begin
            @(negedge clk);
            n=$fscanf(fd,"%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h\n",
                  rst,quiesce,local_drained,peer_reset_confirmed,open_valid,
                  open_session,rx_session,tx_session,completion_session,
                  er,ea,ej,ev,eid,ex,ey,ez);
            if(n!=17)$fatal(1,"bad vector");
            #1;
            ck(open_ready===er,"administrative readiness");
            ck(open_accepted===ea,"accepted fresh open");
            ck(open_rejected===ej,"consumed invalid open");
            ck(active===ev,"active with reset/quiesce edge inhibition");
            ck(active_session===eid,"no stale session exposed");
            ck(rx_match===ex,"RX full-width match");
            ck(tx_match===ey,"TX full-width match");
            ck(completion_match===ez,"completion full-width match");
            ck(!(open_accepted&&open_rejected),"exclusive command verdict");
            if(open_accepted)opens=opens+1;
            if(open_rejected)rejections=rejections+1;
            if(quiesce||rst)begin
                ck(!active&&!active_session&&!rx_match&&!tx_match&&!completion_match&&!open_ready,
                   "no same-edge offer during reset/quiesce");
                revocations=revocations+1;
            end
            @(posedge clk);#1;
        end
        $fclose(fd);
        ck(opens>100&&rejections>100&&revocations>100,"directed/random coverage");
        $display("PASS session guard %0d cycles %0d checks, %0d fresh opens, %0d rejected opens, %0d reset/quiesce edges",
                 rows,checks,opens,rejections,revocations);
        $finish;
    end
    initial begin #20000000;$fatal(1,"timeout");end
endmodule

`timescale 1ns/1ps
module tb_irq_device_events;
    reg clk=0,rst=1,tw=0,bw=0,ack=0,berr=0;
    always #10 clk=~clk;
    reg[1:0] ta=0;
    reg[3:0] ba=0;
    reg[15:0] td=0,bd=0;
    wire[15:0] tr,br;
    wire tev,done,err,breq;
    timer t(.clk(clk),.rst(rst),.reg_addr(ta),.reg_wdata(td),.reg_write(tw),.reg_rdata(tr),.irq_event(tev));
    blitter b(.clk(clk),.rst(rst),.reg_addr(ba),.reg_wdata(bd),.reg_write(bw),.reg_rdata(br),
        .sdram_addr(),.sdram_we(),.sdram_wdata(),.sdram_rdata(16'hffff),
        .sdram_req(breq),.sdram_ready(1'b1),.sdram_ack(ack),.sdram_error(berr),
        .irq_done(done),.irq_error(err));
    integer checks=0,ticks=0,done_count=0,error_count=0;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s",msg);end
    endtask
    always @(posedge clk)if(!rst)begin
        if(tev)ticks=ticks+1;
        if(done)done_count=done_count+1;
        if(err)error_count=error_count+1;
        ck(!(done&&err),"mutually exclusive blitter events");
    end
    task t_write(input[1:0]a,input[15:0]d);
        begin @(negedge clk);ta=a;td=d;tw=1;@(posedge clk);@(negedge clk);tw=0;end
    endtask
    task b_write(input[3:0]a,input[15:0]d);
        begin @(negedge clk);ba=a;bd=d;bw=1;@(posedge clk);@(negedge clk);bw=0;end
    endtask
    task b_response(input logic bad);
        begin wait(breq);@(posedge clk);@(negedge clk);ack=1;berr=bad;@(posedge clk);@(negedge clk);ack=0;berr=0;end
    endtask
    initial begin
        repeat(3)@(negedge clk);rst=0;
        t_write(1,2);t_write(2,1);
        wait(ticks>=2);@(negedge clk);ta=3;#1;ck(tr[0]&&ticks==2,"repeat timer event while overflow flag remains latched");
        t_write(2,0);t_write(3,1);ta=3;#1;ck(!tr[0],"overflow W1C");
        repeat(10)@(negedge clk);ck(ticks==2,"timer disabled no further events");
        b_write(4,2);b_write(5,1);b_write(8,1);b_write(9,1);
        b_response(0);repeat(5)@(negedge clk);ck(done_count==1&&error_count==0,"successful blitter exactly one done");
        b_write(9,1);b_response(1);repeat(5)@(negedge clk);ck(done_count==1&&error_count==1,"failed transfer exactly one error");
        b_write(4,0);b_write(9,1);b_write(9,1);
        ck(done_count==1&&error_count==3&&!breq,"invalid preflight every start errors even with sticky status");
        $display("PASS IRQ device events %0d checks timer=%0d blit_done=%0d blit_error=%0d",checks,ticks,done_count,error_count);
        $finish;
    end
    initial begin #2000000;$fatal(1,"device event timeout");end
endmodule

`timescale 1ns/1ps
// Wide profile arithmetic and actual word request/response protocol.
// Independent address/data oracle; local synthetic word store, no PHY.
module tb_blitter_wide #(parameter PROFILE_854=0);
    reg clk=0; always #5 clk=~clk;
    reg rst=1,reg_write=0;
    reg [3:0] ra=0;
    reg [15:0] wd=0;
    wire [15:0] status;
    wire [26:0] addr;
    wire we,req,ready,done,err;
    wire [15:0] wdata;
    reg [15:0] rdata=0;
    reg response=0;
    reg pending=0;
    reg [26:0] pending_addr=0;
    integer cycles=0,checks=0,requests=0,reads=0,writes=0,done_irqs=0,error_irqs=0;
    integer stage=0,idx=0;
    localparam integer WIDTH=PROFILE_854?854:720;
    localparam integer PITCH=WIDTH/2;
    localparam integer WORDS=PITCH*480;
    localparam [26:0] BASE=27'h4000000-WORDS;
    assign ready=!pending&&(cycles%5!=2);
    blitter #(.WIDE_720(!PROFILE_854),.NATIVE_854(PROFILE_854)) dut(.clk(clk),.rst(rst),.reg_addr(ra),.reg_wdata(wd),.reg_write(reg_write),.reg_rdata(status),
        .sdram_addr(addr),.sdram_we(we),.sdram_wdata(wdata),.sdram_rdata(rdata),.sdram_req(req),
        .sdram_ready(ready),.sdram_ack(response),.sdram_error(1'b0),.irq_done(done),.irq_error(err));
    task ck(input logic ok,input string msg);
        if(ok!==1'b1)$fatal(1,"check %0d: %s stage=%0d addr=%h idx=%0d",checks,msg,stage,addr,idx);
        checks=checks+1;
    endtask
    always @(posedge clk)begin
        response<=0;cycles<=cycles+1;
        if(rst)pending<=0;
        else begin
            if(done)done_irqs<=done_irqs+1;
            if(err)error_irqs<=error_irqs+1;
            if(req&&ready)begin
                requests<=requests+1;
                if(we)writes<=writes+1;else reads<=reads+1;
                case(stage)
                    1:ck(we&&addr==BASE+idx&&wdata==16'ha5a5,"full wide fill sequential, exact maximum DDR word");
                    // one odd pixel width at the last column, three rows.
                    2:ck(addr==27'h200000+(idx/2)*PITCH+PITCH-1&&we==(idx%2==1)&&
                           (!we||wdata==16'h6cda),"odd high pixel preserves existing low byte with profile word pitch");
                    // Copy two words per row, source and destination independent pitch.
                    3:case(idx%4)
                        0:ck(!we&&addr==27'h100000+(idx/4)*PITCH,"copy source first word");
                        1:ck(we&&addr==27'h110000+(idx/4)*PITCH&&wdata==16'h12da,"copy target first word");
                        2:ck(!we&&addr==27'h100001+(idx/4)*PITCH,"copy source second word");
                        3:ck(we&&addr==27'h110001+(idx/4)*PITCH&&wdata==16'h12da,"copy target second word");
                    endcase
                    // Transparent high byte, opaque low byte; odd tail
                    // preserves the low destination byte on each row.
                    4:case(idx%6)
                        0:ck(!we&&addr==27'h300000+(idx/6)*PITCH,"stamp source first word");
                        1:ck(!we&&addr==27'h310000+(idx/6)*PITCH,"stamp destination first read");
                        2:ck(we&&addr==27'h310000+(idx/6)*PITCH&&wdata==16'habda,"stamp transparent high, opaque low");
                        3:ck(!we&&addr==27'h300001+(idx/6)*PITCH,"stamp source tail");
                        4:ck(!we&&addr==27'h310001+(idx/6)*PITCH,"stamp tail destination read");
                        5:ck(we&&addr==27'h310001+(idx/6)*PITCH&&wdata==16'habcd,"stamp tail preserves both bytes");
                    endcase
                    default:ck(0,"invalid job emitted DMA");
                endcase
                idx=idx+1;pending<=1;pending_addr<=addr;
            end
            if(pending&&cycles%3!=1)begin response<=1;rdata<=(stage==4&&pending_addr>=27'h310000)?16'habcd:16'h12da;pending<=0;end
        end
    end
    task tick;@(posedge clk);#1;@(negedge clk);#1;endtask
    task cfg(input [3:0] a,input [15:0] d);
        ra=a;wd=d;reg_write=1;tick();reg_write=0;
    endtask
    task rect(input [26:0] src,dst,input [15:0] w,h,op,input [7:0] c);
        cfg(0,src[15:0]);cfg(1,{5'b0,src[26:16]});cfg(2,dst[15:0]);cfg(3,{5'b0,dst[26:16]});
        cfg(4,w);cfg(5,h);cfg(6,c);cfg(8,op);
    endtask
    task run(input integer phase,count,input bit failed);
        integer d,e,n;
        stage=phase;idx=0;d=done_irqs;e=error_irqs;
        cfg(9,1);ra=10;#1;n=0;
        while(status[0]&&n<3000000)begin tick();n=n+1;end
        ck(status=={14'b0,failed,1'b0}&&idx==count,"job terminal and exact transaction count");
        tick();ck(done_irqs==d+(failed?0:1)&&error_irqs==e+(failed?1:0),"one terminal interrupt");
        stage=0;
    endtask
    initial begin
        tick();rst=0;
        ra=4;#1;ck(status==WIDTH,"wide default width");ra=5;#1;ck(status==480,"wide default height");
        rect(0,BASE,WIDTH,480,1,8'ha5);run(1,WORDS,0);
        rect(0,BASE+1,WIDTH,480,1,0);run(0,0,1);
        rect(0,0,WIDTH+1,480,1,0);run(0,0,1);
        rect(0,0,WIDTH,481,1,0);run(0,0,1);
        rect(0,0,16'h0401,480,1,0);run(0,0,1);
        rect(0,0,WIDTH,16'h0200,1,0);run(0,0,1);
        rect(0,27'h200000+PITCH-1,1,3,1,8'h6c);run(2,6,0);
        rect(27'h100000,27'h110000,4,3,0,0);run(3,12,0);
        rect(27'h300000,27'h310000,3,3,2,0);cfg(7,16'h12);run(4,18,0);
        $display("PASS %0d-wide blitter %0d checks %0d requests %0d reads %0d writes",WIDTH,checks,requests,reads,writes);$finish;
    end
    initial begin #30000000;$fatal(1,"wide blitter watchdog");end
endmodule

`timescale 1ns/1ps
// Independent HPS Avalon interface scoreboard. One accepted command,
// ordered response and exactly one raw mailbox strobe for valid access.
module tb_atlas_hps_avalon_agent #(parameter NATIVE_POINTER=0,POINTER_WRAPPER=0);
    reg clk=0,rst=1;always #10 clk=~clk;
    reg [4:0] addr=0;
    reg [31:0] wd=0;
    reg [3:0] be=4'hf;
    reg rd=0,wr=0;
    wire waitrequest,rv,wv;
    wire [31:0] data;
    wire [1:0] response;
    wire [4:0] ma;
    wire [31:0] mw;
    wire mr,mwr,fault;
    reg [31:0] mem[0:31];
    wire [31:0] md=mem[ma];
    integer checks=0,reads=0,writes=0,i,j,oldr,oldw;
    generate if(POINTER_WRAPPER)begin: fixed_pointer
    atlas_hps_avalon_agent_pointer dut(.clk(clk),.rst(rst),.avs_address(addr),.avs_writedata(wd),
        .avs_byteenable(be),.avs_read(rd),.avs_write(wr),.avs_waitrequest(waitrequest),
        .avs_readdata(data),.avs_readdatavalid(rv),.avs_writeresponsevalid(wv),.avs_response(response),
        .mailbox_addr(ma),.mailbox_wdata(mw),.mailbox_read(mr),.mailbox_write(mwr),
        .mailbox_rdata(md),.protocol_fault(fault));
    end else begin: generic_agent
    atlas_hps_avalon_agent #(.NATIVE_POINTER(NATIVE_POINTER)) dut(.clk(clk),.rst(rst),.avs_address(addr),.avs_writedata(wd),
        .avs_byteenable(be),.avs_read(rd),.avs_write(wr),.avs_waitrequest(waitrequest),
        .avs_readdata(data),.avs_readdatavalid(rv),.avs_writeresponsevalid(wv),.avs_response(response),
        .mailbox_addr(ma),.mailbox_wdata(mw),.mailbox_read(mr),.mailbox_write(mwr),
        .mailbox_rdata(md),.protocol_fault(fault));
    end endgenerate
    task ck(input logic good,input string msg);begin checks=checks+1;if(good!==1'b1)$fatal(1,"%s a=%h t=%t",msg,addr,$time);end endtask
    always @(posedge clk) begin
        if(rst)begin reads<=0;writes<=0;for(j=0;j<32;j=j+1)mem[j]<=32'h0;end
        else begin
          ck(!(mr&&mwr),"no simultaneous raw access");
          if(mr)reads<=reads+1;
          if(mwr)begin writes<=writes+1;mem[ma]<=mw;end
          ck(!(rv&&wv),"no shared response collision");
        end
    end
    function automatic logic mapped(input [4:0] a);
        mapped=a<=5'h0d||(NATIVE_POINTER&&a==5'h0e)||(a>=5'h10&&a<=5'h1a);
    endfunction
    task request(input [4:0] a,input logic read_en,write_en,input[3:0] mask,
                 input [31:0] value,input [1:0] status,input[31:0] expected,
                 input integer want_r,want_w);
      begin
        @(negedge clk);addr=a;rd=read_en;wr=write_en;be=mask;wd=value;
        while(waitrequest)@(negedge clk);
        oldr=reads;oldw=writes;
        @(posedge clk);#1;ck(waitrequest&&!rv&&!wv,"accepted then busy, no early response");
        @(negedge clk);
        // Change Avalon address/data after acceptance. The adapter must
        // use captured payload, not the next command's current signals.
        rd=0;wr=0;addr=~a;wd=~value;be=0;
        wait(rv||wv);#1;
        ck(response==status&&rv==read_en&&wv==(!read_en&&write_en),"ordered response");
        if(read_en)ck(data===expected,"registered data");
        ck(reads==oldr+want_r&&writes==oldw+want_w,"exact raw side effect count");
        ck(waitrequest,"response not overlapping new accepted command");
        @(posedge clk);#1;ck(!rv&&!wv&&!waitrequest&&!mr&&!mwr,"retired response");
      end
    endtask
    initial begin
        repeat(3)@(posedge clk);#1;ck(waitrequest&&!rv&&!wv&&!mr&&!mwr,"reset blocks transactions");
        @(negedge clk);rst=0;
        for(i=0;i<32;i=i+1)begin
            if(mapped(5'(i)))begin
              request(5'(i),0,1,4'hf,32'habcd0000+i,0,0,0,1);
              request(5'(i),1,0,4'hf,0,0,32'habcd0000+i,1,0);
              request(5'(i),1,0,4'h1,0,0,32'habcd0000+i,1,0);
            end else if(i==30)begin
              request(5'(i),1,0,4'hf,0,0,(NATIVE_POINTER ? 32'h00010001 : 32'h00010000),0,0);
              request(5'(i),0,1,4'hf,0,2,0,0,0);
            end else if(i==31)begin
              request(5'(i),1,0,4'hf,0,0,32'h41543136,0,0);
              request(5'(i),0,1,4'hf,0,2,0,0,0);
            end else begin
              request(5'(i),0,1,4'hf,0,3,0,0,0);
              request(5'(i),1,0,4'hf,0,3,0,0,0);
            end
        end
        for(i=0;i<16;i=i+1)begin
            if(i==0)request(5'h18,0,1,4'(i),32'h55555555,0,0,0,0);
            else if(i==15)request(5'h18,0,1,4'(i),32'h12345678,0,0,0,1);
            else request(5'h18,0,1,4'(i),32'hffffffff,2,0,0,0);
        end
        request(5'h18,1,0,4'hf,0,0,32'h12345678,1,0);
        request(5'h18,1,1,4'hf,32'hdeadbeef,2,0,0,0);
        ck(fault,"bad access latched");
        // Assert reset after Avalon acceptance but before EXEC edge:
        // no incomplete transaction reaches the raw register interface.
        @(negedge clk);addr=5'h18;be=4'hf;wd=0;wr=1;
        @(posedge clk);#1;ck(waitrequest,"accepted before reset");
        @(negedge clk);rst=1;wr=0;rd=0;
        #1;ck(!mwr&&!mr&&!rv&&!wv&&waitrequest,"async reset suppresses outstanding write");
        repeat(3)@(posedge clk);#1;ck(!fault&&writes==0,"reset clears state");
        @(negedge clk);rst=0;
        request(5'h18,0,1,4'hf,32'haaaaaaaa,0,0,0,1);
        // Back-to-back master holds second command while waitrequest is high.
        @(negedge clk);addr=5'h11;wd=32'h11112222;be=4'hf;wr=1;
        @(posedge clk);#1;ck(waitrequest,"first queued");
        @(negedge clk);addr=5'h12;wd=32'h33334444;wr=1;
        wait(wv);@(posedge clk);#1;ck(!waitrequest,"first response retired");
        @(posedge clk);#1;ck(waitrequest,"second accepted");
        @(negedge clk);wr=0;
        wait(wv);@(posedge clk);#1;
        ck(mem[5'h11]==32'h11112222&&mem[5'h12]==32'h33334444&&writes==3,"held next valid transfer exactly once");
        $display("PASS extended HPS Avalon agent %0d checks, atomic strobes, response and byteenable",checks);$finish;
    end
    initial begin #2000000;$fatal(1,"timeout");end
endmodule

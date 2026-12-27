`timescale 1ns/1ps
module tb_mem_burst_arbiter #(parameter N=3);
    reg clk=0,rst=1;
    always #5 clk=~clk;
    reg [N-1:0] q=0,write_req=0,rready=0;
    wire [N-1:0] qr,rv,re,rlast;
    reg [26*N-1:0] qa=0;
    reg [16*N-1:0] qw=0;
    reg [6*N-1:0] qlen=0;
    wire [16*N-1:0] rd;
    wire mq,mw,mrr,fault;
    reg mr=0,mv=0,me=0,ml=0;
    reg [15:0] md=0;
    wire [25:0] ma;
    wire [15:0] mwd;
    wire [5:0] mlen;
    atlas_mem_burst_arbiter #(.MASTERS(N),.MAX_BURST(32)) dut(
        .clk(clk),.rst(rst),.req_valid(q),.req_ready(qr),.req_addr(qa),
        .req_write(write_req),.req_wdata(qw),.req_len(qlen),
        .rsp_valid(rv),.rsp_ready(rready),.rsp_rdata(rd),.rsp_error(re),.rsp_last(rlast),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),
        .mem_req_wdata(mwd),.mem_req_len(mlen),.mem_rsp_valid(mv),.mem_rsp_ready(mrr),
        .mem_rsp_rdata(md),.mem_rsp_error(me),.mem_rsp_last(ml),.protocol_fault(fault));
    integer checks=0,grants=0,backend_cmds=0,beats=0,local_errors=0,rr_next=0;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s checks=%0d grants=%0d",msg,checks,grants); end
    endtask
    task tick; begin @(posedge clk); #1; end endtask
    task reset_all;
        begin @(negedge clk); rst=1; q=0; rready=0; mr=0; mv=0; me=0; ml=0;
            repeat(3) tick; ck(!mq&&!mrr&&qr==0&&rv==0&&!fault,"reset idle");
            @(negedge clk); rst=0; rr_next=0; tick;
        end
    endtask
    function automatic [N-1:0] one(input integer i);
        begin one=0; one[i]=1; end
    endfunction
    task setup(input integer i,input [25:0] a,input [5:0] len,input logic wr);
        begin qa[i*26+:26]=a; qlen[i*6+:6]=len; write_req[i]=wr; qw[i*16+:16]=16'h1234+i[15:0]; end
    endtask
    task accept(input [N-1:0] mask,input integer owner);
        begin @(negedge clk); q=mask; #1;
            ck(qr===one(owner),"round-robin selected owner"); tick;
            ck(!mq&&!mrr&&rv==0,"registered preflight stage, no speculative backend command");
            @(negedge clk); q=0; qa=~qa; qw=~qw; qlen=~qlen; write_req=~write_req; grants=grants+1;
            rr_next=owner==N-1?0:owner+1;
        end
    endtask
    task command(input [25:0] a,input [5:0] len,input logic wr,input [15:0] w);
        begin
            repeat(4) begin tick; ck(mq && ma==a && mlen==len && mw==wr && mwd==w,"stable offered command"); end
            ck(!mrr&&rv==0,"no response before command accepted");
            @(negedge clk); mr=1; tick; @(negedge clk); mr=0;
            backend_cmds=backend_cmds+1;
        end
    endtask
    task response_check(input integer owner,input [15:0] d,input logic error,last);
        integer k;
        begin
            ck(rv===one(owner),"only owner response valid");
            ck(re===(error?one(owner):{N{1'b0}}) &&
               rlast===(last?one(owner):{N{1'b0}}),"error/last owner only");
            for(k=0;k<N;k=k+1) ck(rd[k*16+:16]===(k==owner?d:16'b0),"response data or zero");
        end
    endtask
    task beat(input integer owner,input [15:0] d,input logic error,last,input [15:0] expected,input logic expected_error,expected_last);
        begin
            @(negedge clk); mv=1; md=d; me=error; ml=last; #1;
            ck(mrr,"ready for input beat"); tick;
            @(negedge clk); mv=0; me=0; ml=0;
            response_check(owner,expected,expected_error,expected_last);
            // Only other masters ready, current owner stalls. Buffer must hold.
            rready=~one(owner);
            repeat(3) begin tick; response_check(owner,expected,expected_error,expected_last); ck(qr==0,"no new grant during burst"); if(expected_last) ck(!mrr,"terminal buffer blocks extra beat"); end
            @(negedge clk); rready=one(owner); tick; @(negedge clk); rready=0;
            beats=beats+1;
        end
    endtask
    task valid_transfer(input integer master,input [25:0] a,input [5:0] n,input logic wr,input integer err_index);
        integer k; reg terminal;
        begin
            @(negedge clk); setup(master,a,n,wr);
            accept(one(master),master); command(a,n,wr,16'h1234+master[15:0]);
            for(k=0;k<n;k=k+1) begin
                terminal=(k==n-1 || k==err_index);
                beat(master,16'h5500+k[15:0],k==err_index,terminal,
                    wr||k==err_index?16'b0:16'h5500+k[15:0],k==err_index,terminal);
                if(k==err_index) k=n;
                else if(!terminal) ck(!mq&&qr==0,"no intervening command");
            end
            ck(!fault,"valid transfer has no protocol fault");
        end
    endtask
    task local_invalid(input integer owner,input [25:0] a,input [5:0] n,input logic wr);
        begin
            @(negedge clk); setup(owner,a,n,wr);
            accept(one(owner),owner); ck(!mq,"invalid command never reaches backend");
            tick; ck(!mq,"preflight rejects registered descriptor");
            response_check(owner,0,1,1);
            repeat(3) begin tick; ck(!mq,"local error held"); response_check(owner,0,1,1); end
            @(negedge clk); rready=one(owner); tick; @(negedge clk); rready=0;
            ck(!fault,"local error not fatal"); local_errors=local_errors+1;
        end
    endtask
    integer i,j,m,k;
    initial begin
        reset_all;
        valid_transfer(0,0,1,0,-1); valid_transfer(N-1,26'h3ffffff,1,1,-1);
        valid_transfer(0,26'h3ffffe0,32,0,-1); // max full burst
        valid_transfer(N-1,26'h12345,16,0,0);
        valid_transfer(0,26'h10000,16,0,7);
        valid_transfer(N-1,26'hbed,8,0,7);
        // Each bounded length 1..32 and its exact maximum word address.
        for(i=1;i<=32;i=i+1) valid_transfer(i%N,26'h3ffffff-i[25:0]+1'b1,i[5:0],0,-1);
        local_invalid(0,0,0,0); local_invalid(0,0,33,0);
        local_invalid(N-1,0,2,1); local_invalid(0,26'h3ffffe1,32,0);
        // Persistent contention: bounded quantum in command grants; winner
        // owns every beat regardless of different masters waiting.
        for(i=0;i<8*N;i=i+1) begin
            m=rr_next;
            @(negedge clk); for(j=0;j<N;j=j+1) setup(j,26'h400+j*64,j==0?6'd8:6'd1,0);
            accept({N{1'b1}},m); command(26'h400+m*64,m==0?6'd8:6'd1,0,16'h1234+m[15:0]);
            for(k=0;k<(m==0?8:1);k=k+1) begin
                // Other requests remain asserted while owner waits.
                @(negedge clk); q={N{1'b1}}; #1; ck(qr==0,"contenders cannot steal burst");
                beat(m,16'h8000+k[15:0],0,k==(m==0?7:0),16'h8000+k[15:0],0,k==(m==0?7:0));
                q=0;
            end
        end
        // Exhaust every nonempty request mask from every starting
        // priority. Prime next_master using one local-invalid command,
        // then independently calculate the first circular winner.
        for(i=0;i<N;i=i+1)begin
            for(j=1;j<(1<<N);j=j+1)begin
                local_invalid(i==0?N-1:i-1,0,0,0);
                ck(rr_next==i,"primed independent round-robin pointer");
                @(negedge clk);for(k=0;k<N;k=k+1)setup(k,26'(k+1),0,0);
                m=-1;
                for(k=0;k<N;k=k+1)
                    if(m<0 && (j & (1<<((i+k)%N))))m=(i+k)%N;
                accept(N'(j),m);tick;ck(!mq,"invalid mask winner never offered");
                response_check(m,0,1,1);
                @(negedge clk);rready=one(m);tick;@(negedge clk);rready=0;
            end
        end
        // Second backend beat held while first waits on owner. Only after
        // current response accepted may a new backend beat enter buffer.
        @(negedge clk); setup(0,26'h222,2,0); accept(one(0),0); command(26'h222,2,0,16'h1234);
        @(negedge clk); mv=1; md=16'hca11; ml=0; me=0; tick;
        @(negedge clk); md=16'hab22; ml=1; rready=~one(0);
        repeat(5) begin tick; ck(!mrr,"backend blocked by owner stall"); response_check(0,16'hca11,0,0); end
        @(negedge clk); rready=one(0); #1; ck(mrr,"owner consume gives elastic space");
        tick; response_check(0,16'hab22,0,1);
        @(negedge clk); mv=0; tick; @(negedge clk); rready=0; beats=beats+2;
        // Back-to-back beats with simultaneous owner consume/refill.
        @(negedge clk); setup(0,26'h300,32,0); accept(one(0),0); command(26'h300,32,0,16'h1234);
        @(negedge clk); rready=one(0); mv=1; me=0;
        for(i=0;i<32;i=i+1) begin
            md=16'hb000+i[15:0]; ml=i==31; #1;
            ck(mrr,"one beat per clock, no bubbles"); if(i>0) response_check(0,16'hb000+i[15:0]-1'b1,0,0);
            tick; @(negedge clk); beats=beats+1;
        end
        mv=0; response_check(0,16'hb01f,0,1); tick; @(negedge clk); rready=0;
        ck(!fault,"streaming completed");
        // Malformed early last, missing last, error without last: each
        // terminal local fault response; prohibit new commands until reset.
        for(i=0;i<3;i=i+1) begin
            reset_all;
            @(negedge clk); setup(0,26'h40,i==1?6'd1:6'd4,0);
            accept(one(0),0); command(26'h40,i==1?6'd1:6'd4,0,16'h1234);
            beat(0,16'h9999,i==2,i==0,0,1,1);
            ck(fault,"malformed backend enters fail-stop");
            @(negedge clk); q={N{1'b1}}; repeat(5) begin tick; ck(qr==0&&!mq,"fault blocks all grants"); end
        end
        // Backend may assert its first beat early but must hold it; only
        // accept after command handshake (and never route to another owner).
        reset_all;
        @(negedge clk); setup(N-1,26'h123,1,0); accept(one(N-1),N-1);
        @(negedge clk); mv=1; md=16'h73ac; ml=1; me=0;
        repeat(4) tick; ck(!mrr && rv==0,"early beat not consumed before command");
        @(negedge clk); mr=1; tick;
        @(negedge clk); mr=0; ck(mrr,"early valid now ready");
        tick; response_check(N-1,16'h73ac,0,1);
        @(negedge clk); mv=0; rready=one(N-1); tick; @(negedge clk); rready=0;
        ck(!fault,"early valid response recovered"); backend_cmds=backend_cmds+1; beats=beats+1;
        // Reset with partially received command / held output.
        reset_all;
        @(negedge clk); setup(N-1,26'h100,8,0); accept(one(N-1),N-1); command(26'h100,8,0,16'h1234+(N-1));
        @(negedge clk); mv=1; md=16'h4444; ml=0; tick;
        response_check(N-1,16'h4444,0,0); reset_all; valid_transfer(0,26'h2,1,0,-1);
        $display("PASS burst arbiter N=%0d checks=%0d grants=%0d commands=%0d beats=%0d local_errors=%0d",N,checks,grants,backend_cmds,beats,local_errors);
        $finish;
    end
    initial begin #500000; $fatal(1,"burst arbiter timeout"); end
endmodule

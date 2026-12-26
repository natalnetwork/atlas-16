// Independent round-robin scoreboard and adversarial ready/valid fixtures.
`timescale 1ns/1ps
module tb_mem_arbiter #(parameter integer N=5);
    reg clk=0; always #5 clk=~clk;
    reg rst=1;
    reg [N-1:0] qv=0, qw=0, sr=0;
    reg [N*26-1:0] qa=0;
    reg [N*16-1:0] qd=0;
    wire [N-1:0] qr, sv, se;
    wire [N*16-1:0] sd;
    wire mv,mw,rr;
    wire [25:0] ma;
    wire [15:0] md;
    reg mr=0,rv=0,re=0;
    reg [15:0] rd=0;
    integer checks=0, total=0, ptr=0, grants[0:N-1];
    integer front_accepted=0, back_accepted=0, front_completed=0;
    atlas_mem_arbiter #(.MASTERS(N)) dut(
        .clk(clk),.rst(rst),.req_valid(qv),.req_ready(qr),
        .req_addr(qa),.req_write(qw),.req_wdata(qd),
        .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),
        .mem_req_write(mw),.mem_req_wdata(md),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"N=%0d transaction=%0d: %s",N,total,msg); end
    endtask
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    function automatic [N-1:0] one(input integer i);
        begin one=0; if(i>=0 && i<N) one[i]=1; end
    endfunction
    always @(posedge clk) if(!rst) begin
        ck((qr & (qr-1'b1))==0,"one-hot request ready");
        ck((sv & (sv-1'b1))==0,"one-hot response valid");
        if(|(qv&qr)) front_accepted<=front_accepted+1;
        if(mv && mr) back_accepted<=back_accepted+1;
        if(|(sv&sr)) front_completed<=front_completed+1;
        ck(front_completed<=back_accepted && back_accepted<=front_accepted &&
           front_accepted-front_completed<=1,"one outstanding transfer");
    end
    task reset_all;
        begin
            rst=1; #1; ck(qr==0 && sv==0 && !mv && !rr,"reset suppresses all handshakes");
            tick; qv=0; qw=0; sr=0; mr=0; rv=0; rd=0; re=0;
            ptr=0; front_accepted=0; back_accepted=0; front_completed=0;
            rst=0; #1; ck(qr==0 && sv==0 && !mv && !rr,"reset returns idle");
        end
    endtask
    task fill_payload(input integer port,input integer serial);
        begin
            qa[port*26+:26]=(26'h3ffffff-(port*37+serial*317)) & 26'h3ffffff;
            qd[port*16+:16]=16'hd3e7 ^ (port*93+serial*11);
            qw[port]=(port+serial)&1;
        end
    endtask
    task accept_front(output integer owner,output [25:0] a,output logic w,output [15:0] d);
        integer i,idx;
        begin
            owner=-1;
            for(i=0;i<N;i=i+1) begin
                idx=(ptr+i)%N;
                if(owner<0 && qv[idx]) owner=idx;
            end
            #1; ck(owner>=0 && qr==one(owner),"round-robin grant");
            ck(!mv && !rr && sv==0,"no unaccepted transfer");
            a=qa[owner*26+:26]; w=qw[owner]; d=qd[owner*16+:16];
            tick;
            ptr=(owner+1)%N;
            grants[owner]=grants[owner]+1;
            // Accepted master can offer next transaction immediately; others
            // retain their unaccepted payload. This must not affect the owner.
            fill_payload(owner,total+101);
            #1; ck(mv && ma==a && mw==w && md==d && qr==0,"latched backend request");
        end
    endtask
    task transaction(input integer stall_req,input integer stall_rsp,input integer stall_owner);
        integer owner,i,j;
        reg [25:0] a;
        reg w,err;
        reg [15:0] d,result;
        begin
            accept_front(owner,a,w,d);
            mr=0; sr=0; rv=0;
            for(i=0;i<stall_req;i=i+1) begin
                tick; ck(mv && ma==a && mw==w && md==d && !rr && qr==0 && sv==0,"stable stalled request");
            end
            // Completion can appear on the request acceptance edge; backend
            // holds it until ready. Other responses must never be surfaced.
            result=16'h7135 ^ a[15:0] ^ d;
            err=(total%7)==0;
            mr=1;
            if(stall_rsp==0) begin rv=1; rd=result; re=err; end
            tick; mr=0;
            ck(!mv && rr && qr==0 && sv==0,"wait for backend response");
            for(i=0;i<stall_rsp;i=i+1) begin
                tick; ck(rr && !mv && qr==0 && sv==0,"backend delay blocks new requests");
            end
            rv=1; rd=result; re=err;
            tick;
            // Accepted response is now buffered; backend payload can change.
            rv=0; rd=~result; re=~err;
            sr=~one(owner);
            #1; ck(sv==one(owner) && se[owner]==err && sd[owner*16+:16]==(w||err?16'h0:result),
                "only owner gets response; write/error data normalized");
            for(j=0;j<N;j=j+1) if(j!=owner) ck(sd[j*16+:16]==0 && !se[j],"no nonowner payload");
            for(i=0;i<stall_owner;i=i+1) begin
                tick; ck(sv==one(owner) && se[owner]==err && sd[owner*16+:16]==(w||err?16'h0:result)
                         && qr==0 && !mv && !rr,"owner response stable; other ready ignored");
            end
            sr=one(owner); tick; sr=0;
            ck(sv==0 && !mv && !rr,"response consumed exactly once");
            total=total+1;
        end
    endtask
    integer i,j,owner;
    reg [25:0] a;
    reg w;
    reg [15:0] d;
    initial begin
        for(i=0;i<N;i=i+1) grants[i]=0;
        reset_all;
        // All masters continuously request, backend and owner independently stall.
        for(i=0;i<N;i=i+1) fill_payload(i,i);
        qv={N{1'b1}};
        for(i=0;i<N*100;i=i+1) transaction(i%5,i%4,i%6);
        for(i=0;i<N;i=i+1) ck(grants[i]==100,"persistent request exact round-robin fairness");
        ck(front_accepted==N*100 && back_accepted==front_accepted &&
           front_completed==back_accepted,"exact accepted/completed totals");
        // All nonempty contender masks, with pointer advanced through wrap and
        // gaps. Reset may cancel unaccepted offers.
        for(j=1;j<(1<<N);j=j+1) begin
            reset_all; qv=j;
            for(i=0;i<N;i=i+1) fill_payload(i,j);
            for(i=0;i<N+1;i=i+1) transaction(i%3,i%2,i%3);
        end
        // Reset in SEND: offered backend request not accepted. All endpoints
        // share reset. No stale transfer on re-entry.
        reset_all; qv=one(N-1); fill_payload(N-1,7);
        accept_front(owner,a,w,d); repeat(3) tick; ck(mv&&!mr,"pending SEND");
        reset_all; qv=one(0); fill_payload(0,8); transaction(1,1,1);
        // Reset in WAIT: accepted backend operation, completion not available.
        reset_all; qv=one(N-1); fill_payload(N-1,9);
        accept_front(owner,a,w,d); mr=1; tick; mr=0; ck(rr,"pending WAIT");
        reset_all; qv=one(0); fill_payload(0,10); transaction(1,0,1);
        // Reset in RETURN: buffered response stalled by its owner.
        reset_all; qv=one(N-1); fill_payload(N-1,11);
        accept_front(owner,a,w,d); mr=1; tick; mr=0; rv=1; rd=16'hbeef;
        tick; rv=0; ck(sv==one(N-1),"pending RETURN");
        reset_all; qv=one(0); fill_payload(0,12); transaction(0,0,0);
        // A new contender arrives while another master already owns SEND.
        // Its payload may not replace the captured zero-boundary request.
        reset_all; qv=one(N-1); qa[(N-1)*26+:26]=0; qw[N-1]=0;
        qd[(N-1)*16+:16]=0; accept_front(owner,a,w,d);
        qv=one(0); fill_payload(0,19); #1;
        repeat(3) begin tick; ck(mv && ma==0 && !mw && md==0 && qr==0,"late contender cannot steal SEND"); end
        mr=1; tick; mr=0; rv=1; rd=16'h8001; re=0; tick; rv=0;
        ck(sv==one(N-1) && sd[(N-1)*16+:16]==16'h8001,"late contender cannot steal response");
        sr=one(N-1); tick; sr=0; total=total+1;
        transaction(2,1,2); qv=0; #1;
        repeat(3) begin tick; ck(qr==0 && sv==0 && !mv && !rr,"idle without contenders"); end
        $display("PASS memory arbiter N=%0d: %0d checks, %0d completed transactions",N,checks,total);
        $finish;
    end
    initial begin #20000000; $fatal(1,"arbiter fixture timeout"); end
endmodule

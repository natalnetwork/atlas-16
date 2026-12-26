// Same-clock DMA transport: independent pulse and held-request fixtures.
`timescale 1ns/1ps
module tb_dma_word_bridge #(parameter integer LEVEL=0);
    reg clk=0; always #5 clk=~clk;
    reg rst=1,dev_rst=0,req=0,wr=0;
    reg [26:0] addr=0;
    reg [15:0] wd=0;
    wire ready,done,err;
    wire [15:0] data;
    wire mv,mw,rr;
    wire [25:0] ma;
    wire [15:0] md;
    reg mr=0,rv=0,re=0;
    reg [15:0] rd=0;
    integer checks=0,accepted=0,backend=0,completed=0;
    atlas_dma_word_bridge #(.LEVEL_REQUEST(LEVEL)) dut(.clk(clk),.rst(rst),.dev_rst(dev_rst),
        .dev_req(req),.dev_ready(ready),.dev_addr(addr),.dev_write(wr),.dev_wdata(wd),
        .dev_done(done),.dev_error(err),.dev_rdata(data),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"LEVEL=%0d: %s",LEVEL,msg); end
    endtask
    always @(posedge clk) if(!rst) begin
        if(req&&ready) accepted<=accepted+1;
        if(mv&&mr) backend<=backend+1;
        if(done) completed<=completed+1;
        ck(!err||done,"error qualifies completion only");
        ck(!(ready&&done),"cannot accept during completion");
    end
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    task start(input [26:0] a,input logic w,input [15:0] d);
        integer n; begin
            n=0; while(!ready && n<30) begin tick; n=n+1; end
            ck(ready,"device bridge ready");
            addr=a; wr=w; wd=d; req=1; tick;
            if(!LEVEL) req=0;
            // Pulse producers may freely change outputs after launch. A
            // level producer holds them; the stored request is independent.
            if(!LEVEL) begin addr=~a; wr=~w; wd=~d; end
        end
    endtask
    task finish(input [15:0] expected,input logic fail,input integer keep_high);
        integer n; begin
            n=0; while(!done && n<30) begin tick; n=n+1; end
            ck(done && err==fail && data===expected,"device completion/data");
            tick; ck(!done && !err && data===expected,"one-cycle completion, stable data for follow-on store");
            if(LEVEL && keep_high>0) begin
                repeat(keep_high) begin tick; ck(!ready && !mv && !done,"held completed level cannot relaunch"); end
            end
            req=0; #1;
            n=0; while(!ready && n<30) begin tick; n=n+1; end
            ck(ready && data===expected,"rearmed, data retained");
        end
    endtask
    task perform(input [26:0] a,input logic w,input [15:0] d,input [15:0] result,input logic fail);
        begin
            start(a,w,d);
            repeat(3) begin
                ck(mv && ma==a[25:0] && mw==w && md==d && !ready && !done,"captured request stable");
                tick;
            end
            mr=1; tick; mr=0;
            repeat(2) begin ck(rr && !mv && !ready && !done,"waiting for completion"); tick; end
            rd=result; re=fail; rv=1; tick; rv=0; rd=~result; re=~fail;
            finish(w||fail?16'h0:result,fail,4);
        end
    endtask
    task clear_device;
        begin dev_rst=1; req=0; #1; ck(!ready&&!done,"device reset gates frontend"); tick; dev_rst=0; end
    endtask
    task reset_board;
        begin rst=1; req=0; #1; ck(!ready&&!done&&!mv&&!rr,"shared reset gates all transfers");
            tick; mr=0; rv=0; re=0; rd=0; dev_rst=0; rst=0; #1; ck(ready,"board reset idle"); end
    endtask
    integer i,b,c;
    initial begin
        reset_board;
        perform(27'h0,0,16'h1234,16'h55aa,0);
        perform(27'h3ffffff,1,16'h8001,16'hdead,0);
        perform(27'h123456,0,16'hca5e,16'hfedc,1);
        perform(27'h123456,1,16'hbeef,16'hfeed,1);
        // All upper-half addresses must fail locally, including boundary.
        b=backend;
        start(27'h4000000,0,0); ck(!mv,"upper boundary rejected"); finish(0,1,2);
        start(27'h7ffffff,1,16'hffff); ck(!mv,"upper maximum rejected"); finish(0,1,2);
        ck(backend==b,"no upper-half backend acceptance");
        // Long deterministic sweep includes both high-bit aliases and legal
        // words with the same low bits, varied direction and payload.
        for(i=0;i<80;i=i+1) begin
            perform((i*27'h00c2ab)&27'h3ffffff,i&1,16'h8000^i,16'h7123^i,i%9==0);
            b=backend;
            start(27'h4000000|((i*27'h00c2ab)&27'h3ffffff),i&1,16'h8000^i);
            ck(!mv,"invalid address not truncated"); finish(0,1,0);
            ck(backend==b,"invalid address has no backend operation");
        end
        // Reset during SEND, before downstream acceptance: once offered the
        // request cannot be withdrawn; completion discarded after drain.
        start(27'h100,1,16'h3579); b=backend; c=completed;
        clear_device; repeat(3) begin tick; ck(mv&&ma==26'h100&&mw&&md==16'h3579&&!ready&&!done,"cancelled request remains offered"); end
        mr=1; tick; mr=0; rd=16'hbeef; re=0; rv=1; tick; rv=0;
        ck(ready && !done && backend==b+1 && completed==c,"cancelled request drains exactly once");
        // Reset while waiting with response delayed; held source must not
        // relaunch after drain until releasing its old level.
        start(27'h105,0,0); mr=1; tick; mr=0; c=completed; b=backend;
        dev_rst=1; #1; tick; dev_rst=0;
        repeat(4) begin tick; ck(rr&&!done&&!ready,"local reset drains delayed response"); end
        rd=16'h55aa; re=0; rv=1; tick; rv=0;
        ck(!done && !err && completed==c && backend==b,"delayed stale response discarded");
        if(LEVEL) begin
            repeat(3) begin tick; ck(!ready && !mv && !done,"cancelled level requires release"); end
            req=0; tick;
        end
        ck(ready,"rearmed after cancelled response");
        // Zero-latency responder may assert valid at request acceptance but
        // must hold it until ready. The bridge must not drop such completion.
        start(27'h106,0,0); mr=1; rv=1; rd=16'h9abc; re=0;
        tick; mr=0; ck(rr && !done,"early response held");
        tick; rv=0; finish(16'h9abc,0,2);
        // Reset with response arriving on same edge.
        start(27'h101,0,0); mr=1; tick; mr=0; c=completed;
        dev_rst=1; req=0; rd=16'h1234; re=1; rv=1; tick;
        dev_rst=0; rv=0; #1;
        ck(ready && !done && !err && completed==c,"discard simultaneous reset/response");
        perform(27'h101,0,0,16'h5678,0);
        // Reset after completion buffered but before consumer edge.
        start(27'h102,0,0); mr=1; tick; mr=0; rd=16'h0001; re=0; rv=1; tick; rv=0;
        ck(done,"completion offered"); c=completed; clear_device; #1;
        ck(ready && !done && completed==c,"local reset suppresses pending done");
        // Shared board reset cancels pending transaction only when backend also resets.
        start(27'h103,1,16'h1111); mr=1; tick; mr=0; ck(rr,"pending backend operation");
        reset_board; perform(27'h104,1,16'h2222,0,0);
        $display("PASS DMA word bridge LEVEL=%0d: %0d checks, %0d device accepts, %0d backend accepts, %0d completions",
                  LEVEL,checks,accepted,backend,completed); $finish;
    end
    initial begin #1000000; $fatal(1,"DMA bridge timeout"); end
endmodule

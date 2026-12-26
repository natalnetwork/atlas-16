// Actual blitter -> DMA bridge -> fair arbiter -> simulation-only word store.
// Competing master seeds and reads independent memory, never a fake ack.
`timescale 1ns/1ps
module tb_blitter_dma;
    reg clk=0; always #5 clk=~clk;
    reg rst=1,reg_write=0;
    reg [3:0] ra=0;
    reg [15:0] wd=0;
    wire [15:0] status;
    wire [26:0] ba;
    wire bw,bq,br,bd,be,transport_ready;
    reg permit_device=1;
    assign br=transport_ready && permit_device;
    wire [15:0] bdata,bout;
    wire cv,cr,cw,sv,sr,se;
    wire [25:0] ca;
    wire [15:0] cd,sd;
    reg tv=0,tw=0,tr_rsp=0;
    reg [25:0] ta=0;
    reg [15:0] td=0;
    wire tr,tv_rsp,te;
    wire [15:0] tp;
    wire mv,mr,mw,rv,rr,re,refresh_block;
    wire [25:0] ma;
    wire [15:0] md,rd;
    reg allow_service=1,inject_error=0;
    integer checks=0,blit_ops=0,blit_reads=0,blit_writes=0,test_ops=0;
    blitter blit(.clk(clk),.rst(rst),.reg_addr(ra),.reg_wdata(wd),
        .reg_write(reg_write),.reg_rdata(status),.sdram_addr(ba),.sdram_we(bw),
        .sdram_wdata(bdata),.sdram_rdata(bout),.sdram_req(bq),
        .sdram_ready(br),.sdram_ack(bd),.sdram_error(be));
    atlas_dma_word_bridge bridge(.clk(clk),.rst(rst),.dev_rst(1'b0),
        .dev_req(bq && permit_device),.dev_ready(transport_ready),.dev_addr(ba),.dev_write(bw),.dev_wdata(bdata),
        .dev_done(bd),.dev_error(be),.dev_rdata(bout),
        .mem_req_valid(cv),.mem_req_ready(cr),.mem_req_addr(ca),.mem_req_write(cw),
        .mem_req_wdata(cd),.mem_rsp_valid(sv),.mem_rsp_ready(sr),.mem_rsp_rdata(sd),.mem_rsp_error(se));
    atlas_mem_arbiter #(.MASTERS(2)) arb(.clk(clk),.rst(rst),
        .req_valid({tv,cv}),.req_ready({tr,cr}),.req_addr({ta,ca}),.req_write({tw,cw}),.req_wdata({td,cd}),
        .rsp_valid({tv_rsp,sv}),.rsp_ready({tr_rsp,sr}),.rsp_rdata({tp,sd}),.rsp_error({te,se}),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
    atlas_sparse_memory #(.SLOTS(1024)) mem(.clk(clk),.rst(rst),.allow_service(allow_service),
        .inject_error(inject_error),.req_valid(mv),.req_ready(mr),.req_addr(ma),.req_write(mw),
        .req_wdata(md),.rsp_valid(rv),.rsp_ready(rr),.rsp_rdata(rd),.rsp_error(re),
        .refresh_block(refresh_block));
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s addr=%h status=%h",msg,ba,status); end
    endtask
    always @(posedge clk) if(!rst) begin
        if(cv&&cr) begin
            blit_ops<=blit_ops+1;
            if(cw) blit_writes<=blit_writes+1; else blit_reads<=blit_reads+1;
        end
        if(tv&&tr) test_ops<=test_ops+1;
        ck(!(tv_rsp&&sv),"single response owner");
    end
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    task cfg(input [3:0] a,input [15:0] d);
        begin ra=a; wd=d; reg_write=1; tick; reg_write=0; end
    endtask
    task readreg(input [3:0] a,input [15:0] d);
        begin ra=a; #1; ck(status===d,"register readback"); end
    endtask
    task config_rect(input [26:0] sa,input [26:0] da,input [15:0] w,input [15:0] h,input [15:0] op,input [7:0] color);
        begin cfg(0,sa[15:0]); cfg(1,{5'b0,sa[26:16]}); cfg(2,da[15:0]); cfg(3,{5'b0,da[26:16]});
            cfg(4,w); cfg(5,h); cfg(6,color); cfg(8,op); end
    endtask
    task start;
        begin cfg(9,1); ra=10; #1; end
    endtask
    task wait_idle(input logic fail);
        integer n; begin ra=10; #1; n=0;
            while(status[0] && n<30000) begin tick; n=n+1; end
            ck(status=={14'b0,fail,1'b0},"idle and expected error status");
        end
    endtask
    task test_mem(input [25:0] a,input logic w,input [15:0] d,input [15:0] exp);
        integer n; begin ta=a; tw=w; td=d; tv=1; #1; n=0;
            while(!tr && n<30000) begin tick; n=n+1; end
            ck(tr,"test master request"); tick; tv=0;
            n=0; while(!tv_rsp && n<30000) begin tick; n=n+1; end
            ck(tv_rsp && !te && tp===exp,"test master data"); tr_rsp=1; tick; tr_rsp=0;
        end
    endtask
    task reject_config(input [26:0] sa,input [26:0] da,input [15:0] w,input [15:0] h,input [15:0] op);
        integer b; begin b=blit_ops; config_rect(sa,da,w,h,op,8'hac);
            start; wait_idle(1); repeat(4) tick; ck(blit_ops==b,"invalid rectangle never touches memory"); end
    endtask
    integer b,r,w,i;
    initial begin
        tick; rst=0; readreg(5,256);
        // Two words per row, 256-word stride, neighbors remain unchanged.
        test_mem(26'h101,1,16'h1111,0); test_mem(26'h104,1,16'h2222,0);
        test_mem(26'h204,1,16'h3333,0);
        config_rect(27'h7ffffff,27'h102,4,2,1,8'ha5);
        b=blit_ops; r=blit_reads; permit_device=0; start; ck(status==1,"fill busy");
        repeat(5) begin tick; ck(bq && bw && ba==27'h102 && bdata==16'ha5a5 && blit_ops==b,
            "device request stable before ready"); end
        permit_device=1;
        cfg(6,8'h44); // busy config write must be ignored
        test_mem(26'h765432,1,16'h9876,0); // concurrent unrelated master
        wait_idle(0); ck(blit_ops==b+4&&blit_reads==r,"four fill writes, no reads");
        readreg(6,8'ha5);
        test_mem(26'h102,0,0,16'ha5a5); test_mem(26'h103,0,0,16'ha5a5);
        test_mem(26'h202,0,0,16'ha5a5); test_mem(26'h203,0,0,16'ha5a5);
        test_mem(26'h101,0,0,16'h1111); test_mem(26'h104,0,0,16'h2222);
        test_mem(26'h204,0,0,16'h3333);
        // COPY with independent row data.
        test_mem(26'h500,1,16'h12ae,0); test_mem(26'h501,1,16'hbeef,0);
        test_mem(26'h600,1,16'h8001,0); test_mem(26'h601,1,16'h6677,0);
        config_rect(27'h500,27'h800,4,2,0,0); r=blit_reads; w=blit_writes;
        start; wait_idle(0); ck(blit_reads==r+4&&blit_writes==w+4,"four copy reads/writes");
        test_mem(26'h800,0,0,16'h12ae); test_mem(26'h801,0,0,16'hbeef);
        test_mem(26'h900,0,0,16'h8001); test_mem(26'h901,0,0,16'h6677);
        test_mem(26'h802,0,0,0);
        // Invalid geometry and opcodes must have no DMA side effects.
        reject_config(0,0,0,1,1); reject_config(0,0,3,1,1);
        reject_config(0,0,514,1,1); reject_config(0,0,16'h0402,1,1);
        reject_config(0,0,2,0,1); reject_config(0,0,2,257,1);
        reject_config(0,0,2,16'h0201,1); reject_config(0,0,2,1,2);
        reject_config(0,0,2,1,3); reject_config(0,0,2,1,16'h0101);
        reject_config(0,27'h4000000,2,1,1);
        reject_config(0,27'h3ffffff,4,1,1);
        reject_config(0,27'h3ffff00,2,2,1);
        reject_config(27'h3ffffff,0,2,2,0);
        // valid maximum address and height=256 (not zero/truncated).
        config_rect(0,27'h3ffffff,2,1,1,8'h7e); start; wait_idle(0);
        test_mem(26'h3ffffff,0,0,16'h7e7e);
        config_rect(0,27'h20000,2,256,1,8'h6c); readreg(5,256); w=blit_writes;
        start; wait_idle(0); ck(blit_writes==w+256,"256-row fill exactly");
        for(i=0;i<256;i=i+1) test_mem(26'h20000+i*256,0,0,16'h6c6c);
        test_mem(26'h30000,0,0,0);
        // Failed read aborts COPY without subsequent write.
        config_rect(27'h500,27'ha00,4,1,0,0); r=blit_reads; w=blit_writes;
        inject_error=1; start; wait_idle(1); inject_error=0;
        ck(blit_reads==r+1 && blit_writes==w,"read error aborts copy");
        test_mem(26'ha00,0,0,0);
        // Failed WRITE aborts after first request; no success status or further write.
        config_rect(0,27'hb00,4,1,1,8'hbb); w=blit_writes;
        inject_error=1; start; wait_idle(1); inject_error=0;
        ck(blit_writes==w+1,"write error aborts fill");
        test_mem(26'hb00,0,0,0); test_mem(26'hb01,0,0,0);
        config_rect(0,27'hb00,2,1,1,8'hda); start; wait_idle(0);
        test_mem(26'hb00,0,0,16'hdada);
        $display("PASS blitter DMA %0d checks, %0d blitter reads, %0d writes, %0d competing master requests",
                checks,blit_reads,blit_writes,test_ops); $finish;
    end
    initial begin #10000000; $fatal(1,"blitter DMA timeout"); end
endmodule

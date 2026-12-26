`timescale 1ns/1ps
module tb_vga_prefetch;
    reg clk=0,pix=0,rst=1;
    always #5 clk=~clk;
    always #13 pix=~pix;
    reg frame_valid=0,overrun=0,progress_valid=0;
    reg [15:0] progress_frame=0;
    reg [8:0] progress_floor=0;
    reg [43:0] descriptor=0;
    wire frame_ready,busy,frame_error,fault;
    wire [1:0] start,start_ready,put,put_ready,abort_fill,fill_error,available;
    wire [51:0] bases;
    wire [31:0] frames,data;
    wire [15:0] lines;
    wire [1:0] color;
    wire mq,mr,rv,rr;
    wire [25:0] ma;
    reg allow_req=1,allow_rsp=1,inject_error=0;
    wire [15:0] rd;
    wire re;
    atlas_vga_prefetch dut(.clk(clk),.rst(rst),.frame_valid(frame_valid),.frame_ready(frame_ready),
        .frame_descriptor(descriptor),.frame_overrun(overrun),
        .progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor),.busy(busy),.frame_error(frame_error),.fault(fault),
        .slot_start(start),.slot_start_ready(start_ready),.slot_base(bases),.slot_frame(frames),
        .slot_y(lines),.slot_color(color),.slot_fill_error(fill_error),.slot_put_valid(put),
        .slot_put_ready(put_ready),.slot_put_data(data),.slot_abort(abort_fill),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_data(rd),.mem_rsp_error(re));
    // Deterministic read-only backend, with arbitrary request/response stalls.
    reg pending=0,err=0;
    reg [25:0] addr=0;
    integer accepted=0,completed=0,stored=0,aborted=0,starts=0,checks=0;
    function automatic [15:0] data_for(input [25:0] a);
        data_for=a[15:0]^{6'b101011,a[25:16]};
    endfunction
    assign mr=allow_req&&!pending&&!rst;
    assign rv=allow_rsp&&pending&&!rst;
    assign rd=data_for(addr);
    assign re=err;
    always @(posedge clk) begin
        if(rst) pending<=0;
        else begin
            if(mq&&mr) begin pending<=1; addr<=ma; err<=inject_error; accepted<=accepted+1; end
            if(rv&&rr) begin pending<=0; completed<=completed+1; end
            if(|(start&start_ready)) starts<=starts+1;
            if(|(put&put_ready)) stored<=stored+1;
            if(|abort_fill) aborted<=aborted+1;
        end
    end
    reg [1:0] rd_en=0,release_slot=0;
    reg [7:0] index=0;
    wire [1:0] read_valid;
    wire [51:0] pixel_base,read_tag;
    wire [31:0] pixel_frame,read_frame,read_data;
    wire [15:0] pixel_y;
    wire [1:0] pixel_color;
    genvar i;
    generate for(i=0;i<2;i=i+1) begin: slots
        atlas_vga_line_slot slot(.sys_clk(clk),.sys_rst(rst),.start(start[i]),.start_ready(start_ready[i]),
            .line_base(bases[26*i+:26]),.line_frame(frames[16*i+:16]),.line_y(lines[8*i+:8]),.line_color(color[i]),
            .fill_error(fill_error[i]),.put_valid(put[i]),.put_ready(put_ready[i]),.put_data(data[16*i+:16]),
            .abort_fill(abort_fill[i]),.pixel_clk(pix),.pixel_rst(rst),.available(available[i]),
            .pixel_base(pixel_base[26*i+:26]),.pixel_frame(pixel_frame[16*i+:16]),.pixel_line(pixel_y[8*i+:8]),
            .pixel_color(pixel_color[i]),.read_enable(rd_en[i]),.read_index(index),.read_valid(read_valid[i]),
            .read_tag(read_tag[26*i+:26]),.read_frame(read_frame[16*i+:16]),.read_data(read_data[16*i+:16]),
            .release_slot(release_slot[i]));
    end endgenerate
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s check=%0d req=%0d stored=%0d",msg,checks,accepted,stored); end
    endtask
    task st; begin @(posedge clk); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    task frame(input [15:0] id,input logic c,input [25:0] b,input logic invalid);
        begin @(negedge clk); ck(frame_ready,"descriptor always accepted");
            frame_valid=1; descriptor={id,c,b,invalid}; st;
            @(negedge clk); frame_valid=0;
        end
    endtask
    task release_line(input integer slot);
        begin @(negedge pix); release_slot[slot]=1; pt;
            @(negedge pix); release_slot[slot]=0;
        end
    endtask
    task verify_line(input [15:0] id,input logic c,input [25:0] b,input [7:0] y);
        integer slot,k,n;
        begin
            wait((available[0] && pixel_frame[15:0]==id && pixel_y[7:0]==y) ||
                 (available[1] && pixel_frame[31:16]==id && pixel_y[15:8]==y)); #1;
            slot=(available[0] && pixel_frame[15:0]==id && pixel_y[7:0]==y)?0:1;
            ck(pixel_base[26*slot+:26]===b && pixel_color[slot]===c,"line descriptor exact");
            n=c?256:32;
            for(k=0;k<n;k=k+1) begin
                @(negedge pix); rd_en[slot]=1; index=k[7:0]; pt;
                ck(read_valid[slot] && read_tag[26*slot+:26]===b+k[25:0] &&
                   read_frame[16*slot+:16]===id && read_data[16*slot+:16]===data_for(b+k[25:0]),
                   "confirmed data/tag exact");
            end
            @(negedge pix); rd_en[slot]=0;
            release_line(slot);
        end
    endtask
    task reset_all;
        begin @(negedge clk); rst=1; frame_valid=0; overrun=0; progress_valid=0; progress_frame=0; progress_floor=0;
            allow_req=1; allow_rsp=1; inject_error=0;
            repeat(4) pt; @(negedge clk); rst=0; repeat(4) st;
            ck(!busy&&!frame_error&&!fault&&!mq&&!pending&&!available,"reset clears all");
        end
    endtask
    integer b,s,c,a,j;
    initial begin
        repeat(4) pt; @(negedge clk); rst=0; repeat(4) st;
        // Entire monochrome frame, max physical address; exactly 256 rows.
        frame(16'h1,0,26'h3ffe000,0);
        for(j=0;j<256;j=j+1) verify_line(16'h1,0,26'h3ffe000+j*32,j[7:0]);
        repeat(10) st; ck(!busy&&!frame_error&&accepted==8192&&stored==8192&&starts==256,
                          "full mono frame exact length");
        b=accepted; s=stored; c=starts;
        frame(16'h2a,1,26'h3ff0000,0);
        // Let both slots fill before any read; no third request while full.
        wait(available==2'b11); repeat(7) st;
        ck(accepted==b+512 && stored==s+512 && !mq,"two full slots backpressure");
        for(j=0;j<256;j=j+1) verify_line(16'h2a,1,26'h3ff0000+j*256,j[7:0]);
        repeat(10) st; ck(!busy&&!frame_error&&accepted==b+65536&&stored==s+65536&&starts==c+256,
                          "full color frame exact length");
        b=accepted; s=stored;
        frame(2,1,26'h3ff0001,0); repeat(10) st;
        ck(frame_error&&!busy&&accepted==b,"preflight rejects overflow");
        frame(3,0,0,1); repeat(10) st;
        ck(frame_error&&!busy&&accepted==b,"invalid descriptor rejected");
        // Stall request before acceptance and replace frame twice. Old request
        // remains visible at old address until accepted and response drained.
        @(negedge clk); allow_req=0; allow_rsp=0;
        frame(4,1,26'h3ff0000,0); wait(mq); #1;
        ck(ma==26'h3ff0000,"old request offered");
        frame(5,0,26'h200,0); frame(6,1,26'h10000,0);
        repeat(6) begin st; ck(mq&&ma==26'h3ff0000&&!pending&&stored==s,"held old request despite cancel"); end
        @(negedge clk); allow_req=1; inject_error=1;
        wait(pending); #1;
        repeat(5) st; ck(!mq&&busy&&stored==s,"drain old accepted read");
        // Even an error for the cancelled request must not poison new frame.
        @(negedge clk); allow_rsp=1; inject_error=0;
        verify_line(6,1,26'h10000,0); ck(!frame_error&&stored>=s+256,"latest color line valid");
        // Cancel midline after some confirmed writes, including held response.
        wait(mq); @(negedge clk); allow_rsp=0;
        wait(pending); #1; b=accepted; s=stored;
        frame(7,0,26'h3000,0); repeat(5) st;
        ck(pending&&stored==s&&!mq,"cancelled outstanding completion not used");
        // Release any fully completed previous line if it reached publication.
        if(available[0]) release_line(0);
        if(available[1]) release_line(1);
        @(negedge clk); allow_rsp=1;
        verify_line(7,0,26'h3000,0);
        // Replace a frame on the would-be last PUT of a monochrome line.
        // No old line may publish, even though all bus responses succeeded.
        reset_all; s=stored; frame(16'h17,0,26'h4000,0);
        wait(stored==s+31 && |put);
        @(negedge clk); frame_valid=1; descriptor={16'h18,1'b0,26'h4100,1'b0};
        st; ck(stored==s+31 && !available,"new frame beats final old put");
        @(negedge clk); frame_valid=0;
        verify_line(16'h18,0,26'h4100,0);
        // Backend error aborts partial fill and ends this frame. New frame recovers.
        reset_all; frame(8,0,26'h5000,0);
        wait(|put); @(negedge clk); inject_error=1;
        wait(frame_error); repeat(8) st;
        ck(!busy&&!fault&&!available,"error abort, never publish partial line");
        b=accepted; repeat(8) st; ck(accepted==b,"no more reads after error");
        @(negedge clk); inject_error=0;
        frame(9,0,26'h6000,0); verify_line(9,0,26'h6000,0);
        // Sticky mailbox-overrun fault while a request is offered but stalled.
        @(negedge clk); allow_req=0;
        wait(mq); #1; b=accepted; s=stored;
        @(negedge clk); overrun=1;
        repeat(5) st; ck(fault&&mq&&accepted==b,"fault drains offered request");
        @(negedge clk); allow_req=1;
        wait(!busy); #1; ck(fault&&stored==s,"fault no stale write");
        b=accepted; frame(10,0,26'h7000,0); repeat(12) st;
        ck(fault&&!busy&&accepted==b,"fault blocks new frames");
        reset_all;
        @(negedge clk); allow_rsp=0;
        frame(16'hffff,0,26'h7000,0); wait(pending); #1; s=stored;
        // Shared reset cancels backend and slot together (not device-only).
        reset_all; ck(stored==s,"reset discards outstanding read");
        frame(0,0,26'h8000,0); verify_line(0,0,26'h8000,0);
        // Watermark-driven stale skip. Hold an old offered request, then
        // age it out; only matching frame ID may advance the row.
        reset_all; @(negedge clk); allow_req=0; allow_rsp=0;
        frame(16'h44,0,26'h1000,0); wait(mq); #1; s=stored; a=aborted;
        @(negedge clk); progress_valid=1; progress_frame=16'h43; progress_floor=9'd200;
        repeat(6) st; ck(aborted==a && ma==26'h1000,"foreign epoch ignored");
        @(negedge clk); progress_frame=16'h44; progress_floor=9'd5;
        repeat(5) st; ck(aborted==a+1 && mq&&ma==26'h1000&&stored==s,"stale offered request held and slot aborted");
        @(negedge clk); allow_req=1; wait(pending);
        @(negedge clk); progress_floor=9'd9; repeat(4) st;
        ck(stored==s&&!mq,"obsolete completion still draining");
        @(negedge clk); allow_rsp=1;
        // floor advances beyond recovered row 7 while draining; latest
        // recovery target is 9+2=11, no stale slot publication.
        verify_line(16'h44,0,26'h1000+26'd352,8'd11);
        // An end-of-picture floor of 256 stops work instead of wrapping.
        @(negedge clk); progress_floor=9'd256; wait(!busy); #1;
        repeat(8) st; ck(!mq&&!busy&&!frame_error,"no work beyond last row");
        // New frame with same numeric ID after board reset is fresh;
        // progress input reset in fixture, no stale floor effect.
        reset_all; frame(16'h44,0,26'h2000,0); verify_line(16'h44,0,26'h2000,8'd0);
        ck(accepted>=completed && completed>=stored,"request/completion/store order");
        $display("PASS VGA prefetch %0d checks %0d requests %0d completions %0d stored %0d starts %0d aborts",checks,accepted,completed,stored,starts,aborted);
        $finish;
    end
    initial begin #5000000; $fatal(1,"prefetch timeout"); end
endmodule

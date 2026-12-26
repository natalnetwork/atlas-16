`timescale 1ns/1ps
// Logic-only end-to-end fixture: no SDRAM pins/timing or physical memory model.
module tb_vga_burst_pipeline #(parameter QUANTUM=16);
    reg sys=0,pix=0,sr=1,pr=1;
    always #10 sys=~sys; // 50 MHz
    always #20 pix=~pix; // 25 MHz, independent clock phase
    reg mode=0;
    reg [26:0] base=27'h3ffe000;
    wire fs,am,ce,miss,underflow,needed,hs,vs,de;
    wire [25:0] ab,word_addr;
    wire [15:0] frame_id;
    wire [9:0] h,v;
    wire [7:0] r,g,b;
    wire word_valid;
    wire [25:0] word_tag;
    wire [15:0] word_frame,word_data;
    wire vq,vr,vv,vready,ve,busy,error,fault;
    wire [25:0] va;
    wire [5:0] vlen;
    wire vlast,protocol_fault;
    wire [15:0] vd;
    atlas_vga_pipeline #(.BURST_WORDS(QUANTUM)) pipe(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .frame_start(fs),.active_mode(am),.active_base(ab),.frame_id(frame_id),
        .config_error(ce),.hcount(h),.vcount(v),.word_valid(word_valid),.word_tag(word_tag),
        .word_frame(word_frame),.word_data(word_data),.busy(busy),.frame_error(error),.fault(fault),
        .mem_req_valid(vq),.mem_req_ready(vr),.mem_req_addr(va),.mem_req_len(vlen),.mem_rsp_valid(vv),
        .mem_rsp_ready(vready),.mem_rsp_data(vd),.mem_rsp_error(ve),.mem_rsp_last(vlast),.mem_protocol_fault(protocol_fault));
    vga_controller scan(.clk_25mhz(pix),.rst(pr),.vga_mode(mode),.fb_base(base),
        .palette_0(8'h24),.palette_1(8'hf3),.word_needed(needed),.word_addr(word_addr),.frame_id(frame_id),
        .frame_start(fs),.active_mode(am),.active_base(ab),.config_error(ce),.underflow(underflow),
        .pixel_miss(miss),.word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .hsync(hs),.vsync(vs),.de(de),.r(r),.g(g),.b(b),.hcount(h),.vcount(v),
        .sprite_valid(1'b0),.sprite_pixel(8'b0),.sprite_frame(16'b0),.sprite_x(10'b0),.sprite_y(10'b0));

    // Two saturated independent read masters exercise bounded arbitration.
    reg compete=1;
    reg cq=0,cpending=0,cq2=0,cpending2=0;
    reg [25:0] ca=26'h180000,ca2=26'h140000;
    wire cr,cv,cerror,clast,cr2,cv2,cerror2,clast2;
    wire [15:0] cd,cd2;
    integer competitor_req=0,competitor_rsp=0,competitor2_req=0,competitor2_rsp=0,video_req=0,video_rsp=0,backend_req=0;
    integer video_errors=0,backend_errors=0;
    function automatic [15:0] memory_word(input [25:0] a);
        memory_word=a[15:0]^{a[23:16]^8'had,{6'b010110,a[25:24]}};
    endfunction
    always @(posedge sys) begin
        if(sr) begin cq<=0; cpending<=0; ca<=26'h180000; cq2<=0; cpending2<=0; ca2<=26'h140000; end
        else begin
            if(!cq&&!cpending&&compete) cq<=1;
            if(cq&&cr) begin cq<=0; cpending<=1; competitor_req<=competitor_req+1; end
            if(cv&&cpending) begin
                if(cerror || !clast || cd!==memory_word(ca)) $fatal(1,"competitor ownership/data");
                cpending<=0; ca<=ca+1'b1; competitor_rsp<=competitor_rsp+1;
            end
            if(!cq2&&!cpending2&&compete) cq2<=1;
            if(cq2&&cr2) begin cq2<=0; cpending2<=1; competitor2_req<=competitor2_req+1; end
            if(cv2&&cpending2) begin
                if(cerror2 || !clast2 || cd2!==memory_word(ca2)) $fatal(1,"second competitor ownership/data");
                cpending2<=0; ca2<=ca2+1'b1; competitor2_rsp<=competitor2_rsp+1;
            end
            if(vq&&vr) begin
                if(vlen==0 || vlen>QUANTUM) $fatal(1,"burst command outside quantum");
                video_req<=video_req+1;
            end
            if(vv&&vready) begin video_rsp<=video_rsp+1; if(ve) video_errors<=video_errors+1; end
        end
    end
    wire mq,mr,mw,rv,rr,re,rlast;
    wire [25:0] ma;
    wire [15:0] md,rd;
    wire [5:0] mlen;
    atlas_mem_burst_arbiter #(.MASTERS(3),.MAX_BURST(32)) bus(
        .clk(sys),.rst(sr),.req_valid({vq,cq2,cq}),
        .req_ready({vr,cr2,cr}),.req_addr({va,ca2,ca}),.req_write(3'b000),.req_wdata(48'b0),
        .req_len({vlen,6'd1,6'd1}),.rsp_valid({vv,cv2,cv}),
        .rsp_ready({vready,cpending2,cpending}),.rsp_rdata({vd,cd2,cd}),
        .rsp_error({ve,cerror2,cerror}),.rsp_last({vlast,clast2,clast}),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_req_len(mlen),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),
        .mem_rsp_error(re),.mem_rsp_last(rlast),.protocol_fault(protocol_fault));
    // Artificial service model: first-word latency (3 extra cycles under
    // stress), thereafter sequential beats up to one per clock, period-7
    // gaps before presenting subsequent beats. Valid never withdrawn on stall.
    // Not derived from any physical SDRAM chip or timing parameters.
    reg slow=0,inject_error=0;
    reg pending=0,beat_valid=0,be=0;
    reg [25:0] addr=0;
    reg [5:0] left=0;
    integer delay_cycles=0,sys_cycles=0;
    assign mr=!sr&&!pending&&(!slow||sys_cycles%7!=0);
    assign rv=!sr&&pending&&beat_valid;
    assign rd=memory_word(addr);
    assign re=be;
    assign rlast=be||left==1;
    always @(posedge sys) begin
        if(sr) begin pending<=0; beat_valid<=0; be<=0; left<=0; delay_cycles<=0; sys_cycles<=0; end
        else begin
            sys_cycles<=sys_cycles+1;
            if(mq&&mr) begin
                if(mw || mlen==0) $fatal(1,"invalid command in read-only fixture");
                pending<=1; addr<=ma; left<=mlen;
                be<=inject_error&&ma>=26'h300000&&ma<26'h310000;
                delay_cycles<=slow?3:0; beat_valid<=!slow; backend_req<=backend_req+1;
            end else if(pending) begin
                if(delay_cycles>0) delay_cycles<=delay_cycles-1;
                else if(rv&&rr) begin
                    if(rlast) begin pending<=0; beat_valid<=0; if(be) backend_errors<=backend_errors+1; end
                    else begin
                        addr<=addr+1'b1; left<=left-1'b1;
                        be<=inject_error && addr+1'b1>=26'h300000 && addr+1'b1<26'h310000;
                        beat_valid<=!slow||sys_cycles%7!=0;
                    end
                end else if(!beat_valid&&(!slow||sys_cycles%7!=0)) beat_valid<=1;
            end
        end
    end

    integer checks=0,total_pixels=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s check=%0d frame=%0d h=%0d v=%0d",msg,checks,frame_id,h,v); end
    endtask
    function automatic [23:0] rgb(input [7:0] c);
        rgb={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    task raster_frame(input [15:0] id,input logic c,input [25:0] base_addr,
                       input integer policy,input integer label_id);
        integer x,y,a,hit,missing,req0,rsp0,comp0,comp20,cy0,err0;
        reg inside_img;
        reg [15:0] word_value;
        reg [7:0] color_value;
        begin
            hit=0; missing=0; req0=video_req; rsp0=video_rsp; comp0=competitor_rsp; comp20=competitor2_rsp; cy0=sys_cycles; err0=video_errors;
            // Starts at h=0/v=0 before frame-start edge. Coordinates derive
            // from independent loop, not DUT-generated address or RGB.
            for(y=0;y<525;y=y+1) for(x=0;x<800;x=x+1) begin
                @(posedge pix);
                ck(h==x && v==y,"raster never stalled");
                #1;
                if(x==0&&y==0) ck(frame_id==id&&am==c&&ab==base_addr&&!ce,"active frame snapshot");
                ck(de===(x<640&&y<480) && hs===!(x>=656&&x<752) &&
                    vs===!(y>=490&&y<492),"DE/sync");
                inside_img=x>=64&&x<576&&y>=112&&y<368;
                if(inside_img) begin
                    total_pixels=total_pixels+1;
                    a=base_addr+(y-112)*(c?256:32)+(x-64)/(c?2:16);
                    word_value=memory_word(a[25:0]);
                    color_value=c?((x-64)%2?word_value[7:0]:word_value[15:8]):
                        (word_value[(x-64)%16]?8'hf3:8'h24);
                    if(miss) begin missing=missing+1; ck({r,g,b}===0,"miss is black"); end
                    else begin hit=hit+1; ck({r,g,b}===rgb(color_value),"hit exact address/data/color"); end
                end else ck({r,g,b}===0&&!miss,"border black, no miss");
                if(x==799&&y==524) ck(underflow===(missing!=0),"sticky frame underflow");
            end
            ck(hit+missing==131072,"complete picture accounted");
            if(policy==0) ck(missing==0,"required miss-free frame");
            if(policy==1) ck(missing==0&&competitor_rsp>comp0&&competitor2_rsp>comp20,"stressed color must be miss-free and both competitors served");
            if(policy==2) ck(missing==131072&&video_errors>err0&&error,"failed backend frame black");
            if(policy!=2) ck(video_rsp-rsp0==(c?65536:8192) &&
                video_req-req0==256*(((c?256:32)+QUANTUM-1)/QUANTUM) &&
                video_errors==err0,"complete frame exact burst/beat counts");
            ck(!fault&&!protocol_fault,"no transport/protocol fault");
            $display("FRAME %0d mode=%0d hits=%0d misses=%0d video_requests=%0d video_responses=%0d competitor_responses=%0d competitor2_responses=%0d system_cycles=%0d video_errors=%0d",
                label_id,c,hit,missing,video_req-req0,video_rsp-rsp0,competitor_rsp-comp0,competitor2_rsp-comp20,sys_cycles-cy0,video_errors-err0);
        end
    endtask
    initial begin
        repeat(4) @(posedge pix); @(negedge sys); sr=0; @(negedge pix); pr=0;
        raster_frame(1,0,26'h3ffe000,0,1);
        @(negedge pix); mode=1; base=27'h3ff0000; compete=0;
        raster_frame(2,1,26'h3ff0000,0,2);
        @(negedge pix); base=27'h200000; compete=1; slow=1;
        raster_frame(3,1,26'h200000,1,3);
        @(negedge pix); base=27'h300000; compete=0; slow=0; inject_error=1;
        raster_frame(4,1,26'h300000,2,4);
        @(negedge pix); mode=0; base=27'h400000; inject_error=0;
        raster_frame(5,0,26'h400000,0,5);
        ck(competitor_rsp>0&&competitor2_rsp>0&&video_errors==1&&backend_errors==1,"both contenders/error exercised");
        $display("PASS VGA burst pipeline Q=%0d %0d checks %0d image pixels",QUANTUM,checks,total_pixels); $finish;
    end
    initial begin #90000000; $fatal(1,"pipeline timeout"); end
endmodule

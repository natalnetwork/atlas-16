`timescale 1ns/1ps
// End-to-end command-level XSD backend fixture, not a physical PHY/board model.
module tb_vga_xsd_audio_pipeline #(parameter QUANTUM=16);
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
    reg [7:0] sound_addr=0;
    reg [15:0] sound_wdata=0;
    reg sound_write=0;
    wire audio_req,audio_ready,audio_rsp,audio_rsp_ready,audio_error,audio_last;
    wire [26:0] audio_addr;
    wire [15:0] audio_data;
    wire audio_refill,audio_fault;
    sound_chip audio(.clk(sys),.rst(sr),.reg_addr(sound_addr),.reg_data(sound_wdata),
        .reg_write(sound_write),.reg_read_strobe(1'b0),.reg_read(),.sdram_addr(audio_addr),
        .sdram_data(audio_data),.sdram_req(audio_req),.sdram_ready(audio_ready),
        .sdram_ack(audio_rsp),.sdram_rsp_ready(audio_rsp_ready),.sdram_error(audio_error),
        .midi_rx(1'b1),.audio_l(),.audio_r(),.mix_left(),.mix_right(),
        .irq_refill(audio_refill),.irq_fault(audio_fault),.irq_midi());
    integer audio_beats=0,audio_samples[0:3],last_sample[0:3],audio_checks=0,k;
    reg [15:0] expected_audio_word;
    function automatic [25:0] voice_base(input integer ch);
        voice_base=26'h100000+26'(ch*32768);
    endfunction
    task sound_wr(input[7:0]a,input[15:0]d);
        begin @(negedge sys);sound_addr=a;sound_wdata=d;sound_write=1;@(posedge sys);@(negedge sys);sound_write=0;end
    endtask
    integer ch_setup;
    initial begin
        wait(!sr);
        for(ch_setup=0;ch_setup<4;ch_setup=ch_setup+1)begin
            sound_wr(8'(16+ch_setup*6),16'(voice_base(ch_setup)));
            sound_wr(8'(17+ch_setup*6),16'(voice_base(ch_setup)>>16));
            sound_wr(8'(18+ch_setup*6),16'd65534);
            sound_wr(8'(19+ch_setup*6),16'd1042);
            sound_wr(8'(20+ch_setup*6),16'd128);
        end
        for(ch_setup=0;ch_setup<4;ch_setup=ch_setup+1)sound_wr(8'(21+ch_setup*6),1);
    end
    always @(posedge sys) begin
        if(sr)begin
            audio_beats=0;audio_checks=0;
            for(k=0;k<4;k=k+1)begin audio_samples[k]=0;last_sample[k]=0;end
        end else begin
            if(audio_rsp&&audio_rsp_ready)begin
                if(audio_error||!audio_last)$fatal(1,"audio shared bus response error/framing");
                audio_beats=audio_beats+1;
            end
            #1;
            if(audio_fault||(|audio.voice_fault))$fatal(1,"PCM underrun/fault under competing load");
            for(k=0;k<4;k=k+1)if(audio.voice_strobe[k])begin
                expected_audio_word=memory_word(voice_base(k)+26'(audio_samples[k]/2));
                if(audio.voice_sample[k]!==((audio_samples[k]%2)?expected_audio_word[7:0]:expected_audio_word[15:8]))
                    $fatal(1,"PCM channel ownership or byte order");
                if(audio_samples[k]>0&&sys_cycles-last_sample[k]!=1042)$fatal(1,"sample period slipped");
                last_sample[k]=sys_cycles;audio_samples[k]=audio_samples[k]+1;audio_checks=audio_checks+1;
            end
        end
    end
    wire mq,mr,mw,rv,rr,re,rlast;
    wire [25:0] ma;
    wire [15:0] md,rd;
    wire [5:0] mlen;
    atlas_mem_burst_arbiter #(.MASTERS(4),.MAX_BURST(32)) bus(
        .clk(sys),.rst(sr),.req_valid({audio_req,vq,cq2,cq}),
        .req_ready({audio_ready,vr,cr2,cr}),.req_addr({audio_addr[25:0],va,ca2,ca}),.req_write(4'b0000),.req_wdata(64'b0),
        .req_len({6'd1,vlen,6'd1,6'd1}),.rsp_valid({audio_rsp,vv,cv2,cv}),
        .rsp_ready({audio_rsp_ready,vready,cpending2,cpending}),.rsp_rdata({audio_data,vd,cd2,cd}),
        .rsp_error({audio_error,ve,cerror2,cerror}),.rsp_last({audio_last,vlast,clast2,clast}),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_req_len(mlen),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),
        .mem_rsp_error(re),.mem_rsp_last(rlast),.protocol_fault(protocol_fault));
    // Actual logical XSD backend plus independent command-level chip model.
    wire backend_initialized,backend_fault,backend_busy,chip,dq_oe;
    wire [2:0] xcmd;
    wire [12:0] xaddr;
    wire [1:0] xbank;
    wire [15:0] dq_out,dq_sample;
    integer sys_cycles=0;
    atlas_xsd_backend backend(.clk(sys),.rst(sr),.req_valid(mq),.req_ready(mr),
        .req_addr(ma),.req_write(mw),.req_wdata(md),.req_len(mlen),
        .rsp_valid(rv),.rsp_ready(rr),.rsp_data(rd),.rsp_error(re),.rsp_last(rlast),
        .initialized(backend_initialized),.deadline_fault(backend_fault),.traffic_busy(backend_busy),
        .cmd(xcmd),.chip(chip),.addr(xaddr),.bank(xbank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    xsd_command_model #(.REGISTER_PHY_OUTPUT(1)) memory(.clk(sys),.rst(sr),.cmd(xcmd),.chip(chip),
        .addr(xaddr),.bank(xbank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    always @(posedge sys) begin
        if(sr) sys_cycles<=0;
        else begin
            sys_cycles<=sys_cycles+1;
            if(backend_fault) $fatal(1,"backend refresh deadline fault");
            if(mq&&mr) backend_req<=backend_req+1;
            if(rv&&rr&&re) backend_errors<=backend_errors+1;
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
            $display("XSD FRAME %0d mode=%0d hits=%0d misses=%0d video_requests=%0d video_responses=%0d competitors=%0d/%0d cycles=%0d refresh=%0d/%0d maxgap=%0d",
                label_id,c,hit,missing,video_req-req0,video_rsp-rsp0,competitor_rsp-comp0,competitor2_rsp-comp20,sys_cycles-cy0,
                memory.refresh_count0,memory.refresh_count1,memory.max_refresh_gap);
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
        @(negedge pix); base=27'h200000; compete=1;
        raster_frame(3,1,26'h200000,1,3);
        @(negedge pix); mode=0; base=27'h400000; compete=1;
        raster_frame(4,0,26'h400000,0,4);
        ck(competitor_rsp>0&&competitor2_rsp>0&&video_errors==0&&backend_errors==0,"both contenders/no errors");
        ck(backend_initialized&&!backend_fault&&memory.refresh_count0>1000&&memory.refresh_count1>1000,"both chips periodically refreshed during graphic traffic");
        ck(audio_beats>5000&&audio_samples[0]>3000&&audio_samples[1]>3000&&audio_samples[2]>3000&&audio_samples[3]>3000,"all 4 PCM channels consume regular samples");
        $display("PASS VGA XSD + PCM Q=%0d raster_checks=%0d pixels=%0d model_checks=%0d audio_beats=%0d samples=%0d/%0d/%0d/%0d audio_checks=%0d",QUANTUM,checks,total_pixels,memory.checks,audio_beats,audio_samples[0],audio_samples[1],audio_samples[2],audio_samples[3],audio_checks); $finish;
    end
    initial begin #90000000; $fatal(1,"pipeline timeout"); end
endmodule

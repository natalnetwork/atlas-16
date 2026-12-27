`timescale 1ns/1ps
// Native HPS DDR read latency fixture; no real HPS arbitration or DDR timing proof.
module tb_vga_720_ddr_audio_sprite_pipeline #(parameter QUANTUM=16, READ_DELAY=4, WAIT_CYCLES=2, ALIGN_NATIVE=0);
    reg sys=0,pix=0,sr=1,pr=1;
    always #10 sys=~sys; // 50 MHz
    always #18.518 pix=~pix; // approximately 27 MHz, independent phase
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
    atlas_vga_pipeline #(.BURST_WORDS(QUANTUM),.WIDE_720(1),.NATIVE_LINE_ALIGN(ALIGN_NATIVE)) pipe(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .frame_start(fs),.active_mode(am),.active_base(ab),.frame_id(frame_id),
        .config_error(ce),.hcount(h),.vcount(v),.word_valid(word_valid),.word_tag(word_tag),
        .word_frame(word_frame),.word_data(word_data),.busy(busy),.frame_error(error),.fault(fault),
        .mem_req_valid(vq),.mem_req_ready(vr),.mem_req_addr(va),.mem_req_len(vlen),.mem_rsp_valid(vv),
        .mem_rsp_ready(vready),.mem_rsp_data(vd),.mem_rsp_error(ve),.mem_rsp_last(vlast),.mem_protocol_fault(protocol_fault));
    wire bg_opaque,sv,sq,sready,srsp,srspready,serr,slast,sfault,smiss;
    wire [7:0] sp;
    wire [15:0] sframe,sdata,stile_errors;
    wire [9:0] sx,sy;
    wire [25:0] sa;
    wire [5:0] slen;
    reg [6:0] spr_addr=0;
    reg [15:0] spr_data=0;
    reg spr_write=0;
    atlas_sprite_pipeline #(.WIDE_720(1)) sprites(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .reg_addr(spr_addr),.reg_wdata(spr_data),.reg_write(spr_write),.frame_start(fs),.frame_id(frame_id),
        .active_mode(am),.config_error(ce),.hcount(h),.vcount(v),.background_opaque(bg_opaque),
        .sprite_valid(sv),.sprite_pixel(sp),.sprite_frame(sframe),.sprite_x(sx),.sprite_y(sy),
        .sys_fault(sfault),.deadline_miss(smiss),.tile_errors(stile_errors),
        .mem_req_valid(sq),.mem_req_ready(sready),.mem_req_addr(sa),.mem_req_len(slen),
        .mem_rsp_valid(srsp),.mem_rsp_ready(srspready),.mem_rsp_data(sdata),.mem_rsp_error(serr),.mem_rsp_last(slast));
    vga_controller #(.WIDE_720(1)) scan(.clk_25mhz(pix),.rst(pr),.vga_mode(mode),.fb_base(base),
        .palette_0(8'h24),.palette_1(8'hf3),.word_needed(needed),.word_addr(word_addr),.frame_id(frame_id),
        .frame_start(fs),.active_mode(am),.active_base(ab),.config_error(ce),.underflow(underflow),
        .pixel_miss(miss),.word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .hsync(hs),.vsync(vs),.de(de),.r(r),.g(g),.b(b),.hcount(h),.vcount(v),
        .background_opaque(bg_opaque),.sprite_valid(sv),.sprite_pixel(sp),.sprite_frame(sframe),.sprite_x(sx),.sprite_y(sy));

    // Two saturated independent read masters exercise bounded arbitration.
    reg compete=1;
    reg cq=0,cpending=0,cq2=0,cpending2=0;
    reg [25:0] ca=26'h180000,ca2=26'h140000;
    wire cr,cv,cerror,clast,cr2,cv2,cerror2,clast2;
    wire [15:0] cd,cd2;
    integer competitor_req=0,competitor_rsp=0,competitor2_req=0,competitor2_rsp=0,video_req=0,video_rsp=0,backend_req=0;
    integer video_native_expected=0,video_native_actual=0;
    integer video_errors=0,backend_errors=0;
    integer sprite_req=0,sprite_rsp=0,sprite_pixels=0;
    function automatic integer xpos(input integer n);
        xpos=n==0?0:n==1?8:n==14?704:n==15?719:n*16;
    endfunction
    function automatic integer ypos(input integer n);
        ypos=n<2?0:n==14?464:n==15?479:32;
    endfunction
    function automatic [25:0] sprite_base(input integer n);
        sprite_base=26'h280000+26'(n*128);
    endfunction
    function automatic [3:0] sprite_flags(input integer n);
        sprite_flags={n[0],n[1],n[0],1'b1};
    endfunction
    task sprite_wr(input[6:0]a,input[15:0]d);
        begin @(negedge sys);spr_addr=a;spr_data=d;spr_write=1;@(posedge sys);@(negedge sys);spr_write=0;end
    endtask
    integer ssetup;
    initial begin
        wait(!sr);
        for(ssetup=0;ssetup<16;ssetup=ssetup+1)begin
            sprite_wr(7'(ssetup*8),16'(xpos(ssetup)));
            sprite_wr(7'(ssetup*8+1),16'(ypos(ssetup)));
            sprite_wr(7'(ssetup*8+2),16'(sprite_base(ssetup)));
            sprite_wr(7'(ssetup*8+3),16'(sprite_base(ssetup)>>16));
            sprite_wr(7'(ssetup*8+4),16'(sprite_flags(ssetup)));
            sprite_wr(7'(ssetup*8+5),0);
        end
    end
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
            if(sq&&sready) begin
                if(slen!=16 || sa<26'h280000 || sa>=26'h280800 || sa[3:0]!=0)
                    $fatal(1,"sprite tile burst length/address");
                sprite_req<=sprite_req+1;
            end
            if(srsp&&srspready)begin
                if(serr || slast!==((sprite_rsp%16)==15)) $fatal(1,"sprite response framing");
                sprite_rsp<=sprite_rsp+1;
            end
            if(sfault||stile_errors!=0) $fatal(1,"sprite system fault/tile error");
            if(vq&&vr) begin
                if(vlen==0 || vlen>QUANTUM) $fatal(1,"burst command outside quantum");
                video_req<=video_req+1;
                video_native_expected<=video_native_expected+(int'(va[3:0])+int'(vlen)+15)/16;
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
    atlas_mem_burst_arbiter #(.MASTERS(5),.MAX_BURST(32)) bus(
        .clk(sys),.rst(sr),.req_valid({sq,audio_req,vq,cq2,cq}),
        .req_ready({sready,audio_ready,vr,cr2,cr}),.req_addr({sa,audio_addr[25:0],va,ca2,ca}),.req_write(5'b0),.req_wdata(80'b0),
        .req_len({slen,6'd1,vlen,6'd1,6'd1}),.rsp_valid({srsp,audio_rsp,vv,cv2,cv}),
        .rsp_ready({srspready,audio_rsp_ready,vready,cpending2,cpending}),.rsp_rdata({sdata,audio_data,vd,cd2,cd}),
        .rsp_error({serr,audio_error,ve,cerror2,cerror}),.rsp_last({slast,audio_last,vlast,clast2,clast}),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_req_len(mlen),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),
        .mem_rsp_error(re),.mem_rsp_last(rlast),.protocol_fault(protocol_fault));
    // Actual protected DDR backend, independent native line data/latency fixture.
    wire enabled,quiescent,config_rejected,port_reset_active;
    reg arm=0;
    wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
    wire [255:0] av_writedata;wire [31:0] av_byteenable;
    reg [255:0] av_readdata=0,pending_data;reg av_readdatavalid=0,pending=0;
    integer sys_cycles=0,delay_count=0,native_reads=0,model_checks=0;
    // The original two blocked cycles per seven are the default.
    // Other profiles vary the length of the contiguous wait window,
    // keeping at least one native acceptance opportunity per seven.
    wire av_waitrequest=(sys_cycles%7>=1&&sys_cycles%7<=WAIT_CYCLES);
    integer native_accept_cycle=0,native_expected_latency=0;
    integer native_responses=0,latency_min=1000000,latency_max=0;
    integer wait_run=0,wait_max=0,wait_total=0;
    integer latency;
    initial if(WAIT_CYCLES<0||WAIT_CYCLES>6||READ_DELAY<0||READ_DELAY>128)
        $fatal(1,"invalid synthetic service profile");
    atlas_hps_ddr_guard backend(.clk(sys),.port_rst(sr),.hps_ready(1'b1),.cfg_verified(1'b1),
        .enable_request(arm),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),
        .enabled(enabled),.quiescent(quiescent),.config_rejected(config_rejected),.port_reset_active(port_reset_active),
        .req_valid(mq),.req_ready(mr),.req_addr(ma),.req_write(mw),.req_wdata(md),.req_len(mlen),
        .rsp_valid(rv),.rsp_ready(rr),.rsp_data(rd),.rsp_error(re),.rsp_last(rlast),
        .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),
        .av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),
        .av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
    always @(posedge sys) begin
        av_readdatavalid<=0;
        if(sr)begin sys_cycles<=0;pending<=0;end
        else begin
            sys_cycles<=sys_cycles+1;
            if(config_rejected)$fatal(1,"synthetic capability rejected");
            if(av_read&&av_waitrequest)begin
                wait_total<=wait_total+1;wait_run<=wait_run+1;
                if(wait_run+1>wait_max)wait_max<=wait_run+1;
                if(wait_run+1>WAIT_CYCLES)$fatal(1,"native wait exceeded fixture limit");
            end else wait_run<=0;
            if(av_readdatavalid)begin
                latency=sys_cycles-native_accept_cycle;
                if(latency!=native_expected_latency)$fatal(1,"native response latency disagrees with accepted phase");
                native_responses<=native_responses+1;
                if(latency<latency_min)latency_min<=latency;
                if(latency>latency_max)latency_max<=latency;
            end
            if(mq&&mr) backend_req<=backend_req+1;
            if(rv&&rr&&re) backend_errors<=backend_errors+1;
            if(pending)begin
                if(delay_count==0)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
                else delay_count<=delay_count-1;
            end
            if(av_write)$fatal(1,"read-only load emitted write");
            if(av_read&&!av_waitrequest)begin
                if(bus.owner==2)video_native_actual<=video_native_actual+1;
                model_checks<=model_checks+1;native_reads<=native_reads+1;
                if(!enabled||pending||av_burstcount!=1||av_byteenable!=32'hffffffff||av_address<27'h0400000||av_address>=27'h0800000)$fatal(1,"native command invalid");
                for(integer lane=0;lane<16;lane=lane+1)pending_data[lane*16+:16]=memory_word(26'((av_address-27'h0400000)*16+lane));
                pending<=1;delay_count<=READ_DELAY+(sys_cycles%7);
                native_accept_cycle<=sys_cycles;
                native_expected_latency<=READ_DELAY+(sys_cycles%7)+2;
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
        integer x,y,yy_scan,a,hit,missing,req0,rsp0,comp0,comp20,cy0,err0,sreq0,srsp0,spix0,n,xx,yy,native0,expected0;
        reg inside_img;
        reg [15:0] word_value,tile_word;
        reg [7:0] color_value,texel;
        reg found,pre_sv;
        reg [7:0] pre_sp;
        reg [15:0] pre_sf;
        reg [9:0] pre_sx,pre_sy;
        begin
            hit=0; missing=0; req0=video_req; rsp0=video_rsp; comp0=competitor_rsp; comp20=competitor2_rsp; cy0=sys_cycles; err0=video_errors;
            native0=video_native_actual;expected0=video_native_expected;
            sreq0=sprite_req;srsp0=sprite_rsp;spix0=sprite_pixels;
            // Starts at h=0/v=0 before frame-start edge. Coordinates derive
            // from independent loop, not DUT-generated address or RGB.
            for(yy_scan=0;yy_scan<525;yy_scan=yy_scan+1) for(x=0;x<858;x=x+1) begin
                y=(yy_scan+480)%525;
                @(posedge pix);
                ck(h==x && v==y,"raster never stalled");
                pre_sv=sv;pre_sp=sp;pre_sf=sframe;pre_sx=sx;pre_sy=sy;
                #1;
                if(x==0&&y==480) ck(frame_id==id&&am==c&&ab==base_addr&&!ce,"active frame snapshot");
                ck(de===(x<720&&y<480) && hs===!(x>=736&&x<798) &&
                    vs===!(y>=489&&y<495),"DE/sync");
                inside_img=c?(x<720&&y<480):(x>=104&&x<616&&y>=112&&y<368);
                if(inside_img) begin
                    total_pixels=total_pixels+1;
                    a=base_addr+(c?y:y-112)*(c?360:32)+(c?x:x-104)/(c?2:16);
                    word_value=memory_word(a[25:0]);
                    color_value=c?(x%2?word_value[7:0]:word_value[15:8]):
                        (word_value[(x-104)%16]?8'hf3:8'h24);
                    if(miss)color_value=0; // tagged sprite may overlay black missing background
                    found=0;
                    if(c)for(n=0;n<16;n=n+1)begin
                        xx=x-xpos(n); yy=y-ypos(n);
                        if(!found&&xx>=0&&xx<16&&yy>=0&&yy<16&&(!(n&1)||color_value==0))begin
                            if(n&1)xx=15-xx;
                            if(n&2)yy=15-yy;
                            tile_word=memory_word(sprite_base(n)+26'(yy*8+xx/2));
                            texel=(xx&1)?tile_word[7:0]:tile_word[15:8];
                            if(texel!=0)begin found=1;color_value=texel;end
                        end
                    end
                    ck(pre_sv===found,"exact sprite presence");
                    if(found)begin
                        sprite_pixels=sprite_pixels+1;
                        ck(pre_sp===color_value&&pre_sf==id&&pre_sx==x&&pre_sy==y,"sprite color/tag independent scoreboard");
                    end
                    if(miss) begin missing=missing+1; ck({r,g,b}===rgb(color_value),"miss background is black, valid sprite may overlay"); end
                    else begin hit=hit+1; ck({r,g,b}===rgb(color_value),"hit exact address/data/color"); end
                end else ck({r,g,b}===0&&!miss&&!pre_sv,"border black, no miss/sprite");
                if(x==857&&y==479) ck(underflow===(missing!=0),"sticky frame underflow");
            end
            $display("DDR FRAME %0d mode=%0d hits=%0d misses=%0d video_requests=%0d video_responses=%0d competitors=%0d/%0d cycles=%0d native_reads=%0d model_checks=%0d delay=%0d",
                label_id,c,hit,missing,video_req-req0,video_rsp-rsp0,competitor_rsp-comp0,competitor2_rsp-comp20,sys_cycles-cy0,
                native_reads,model_checks,READ_DELAY);
            $display("SERVICE FRAME %0d delay=%0d wait_window=%0d latency_min=%0d latency_max=%0d wait_max=%0d wait_total=%0d native_responses=%0d pcm_checks=%0d sprite_miss=%0d",
                label_id,READ_DELAY,WAIT_CYCLES,latency_min,latency_max,wait_max,wait_total,native_responses,audio_checks,smiss);
            $display("ALIGN FRAME %0d align=%0d actual=%0d expected=%0d",label_id,ALIGN_NATIVE,
                video_native_actual-native0,video_native_expected-expected0);
            ck(hit+missing==(c?345600:131072),"complete picture accounted");
            if(policy==0) ck(missing==0,"required miss-free frame");
            if(policy==1) ck(missing==0&&competitor_rsp>comp0&&competitor2_rsp>comp20,"stressed color must be miss-free and both competitors served");
            if(policy==2) ck(missing==(c?345600:131072)&&video_errors>err0&&error,"failed backend frame black");
            if(policy!=2) ck(video_rsp-rsp0==(c?172800:8192) &&
                video_req-req0==(c?480:256)*(((c?360:32)+QUANTUM-1)/QUANTUM) &&
                video_errors==err0,"complete frame exact burst/beat counts");
            if(policy!=2)begin
                ck(video_native_actual-native0==video_native_expected-expected0,"native video reads match accepted word ranges");
                if(QUANTUM==32)ck(video_native_actual-native0==(c?(ALIGN_NATIVE?11040:13680):512),"full frame native traffic exact");
            end
            ck(!fault&&!protocol_fault&&!smiss&&!sfault&&stile_errors==0,"no transport/protocol/sprite deadline fault");
            ck(sprite_req-sreq0==(c?128:0)&&sprite_rsp-srsp0==(c?2048:0),"sprite tile bursts and bytes per frame");
            ck((c&&sprite_pixels>spix0)||(!c&&sprite_pixels==spix0),"sprite presence only in color mode");
            $display("SPRITES frame=%0d requests=%0d beats=%0d visible=%0d",id,sprite_req-sreq0,sprite_rsp-srsp0,sprite_pixels-spix0);
            $display("FRAME %0d mode=%0d hits=%0d misses=%0d video_requests=%0d video_responses=%0d competitor_responses=%0d competitor2_responses=%0d system_cycles=%0d video_errors=%0d",
                label_id,c,hit,missing,video_req-req0,video_rsp-rsp0,competitor_rsp-comp0,competitor2_rsp-comp20,sys_cycles-cy0,video_errors-err0);
        end
    endtask
    initial begin
        repeat(4) @(posedge pix); @(negedge sys); sr=0; arm=1; @(posedge sys); @(negedge sys); arm=0; @(negedge pix); pr=0;
        raster_frame(1,0,26'h3ffe000,0,1);
        @(negedge pix); mode=1; base=27'h3fd5d00; compete=0;
        raster_frame(2,1,26'h3fd5d00,0,2);
        @(negedge pix); base=27'h200000; compete=1;
        raster_frame(3,1,26'h200000,1,3);
        @(negedge pix); mode=0; base=27'h400000; compete=1;
        raster_frame(4,0,26'h400000,0,4);
        ck(competitor_rsp>0&&competitor2_rsp>0&&video_errors==0&&backend_errors==0,"both contenders/no errors");
        ck(enabled&&native_reads>1000,"protected native DDR access sustained");
        ck(audio_beats>5000&&audio_samples[0]>3000&&audio_samples[1]>3000&&audio_samples[2]>3000&&audio_samples[3]>3000,"all 4 PCM channels consume regular samples");
        $display("PASS 720x480 DDR + PCM + SPRITES Q=%0d raster_checks=%0d pixels=%0d model_checks=%0d audio_beats=%0d samples=%0d/%0d/%0d/%0d audio_checks=%0d",QUANTUM,checks,total_pixels,model_checks,audio_beats,audio_samples[0],audio_samples[1],audio_samples[2],audio_samples[3],audio_checks); $finish;
    end
    initial begin #90000000; $fatal(1,"pipeline timeout"); end
endmodule

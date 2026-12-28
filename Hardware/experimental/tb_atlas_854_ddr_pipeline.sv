`timescale 1ns/1ps
// Complete experimental 854 source / 720p60 pixel raster on the actual
// guard, arbiter, Q32 prefetch, frame CDC, three source row memories, four
// PCM voices and existing 720x480 blitter. Native DDR service is synthetic.
// No physical PHY timing claim.
module tb_atlas_854_ddr_pipeline #(parameter integer READ_DELAY=4, WAIT_CYCLES=2, LOAD=2, PREFETCH=0, SHARED=0, CLIENT_RECOVERY=0, REAL_SPRITES=0, parameter FONT_FILE="atlas_native12x21.hex");
    localparam [25:0] VIDEO_BASE=26'h200000, BLIT_BASE=26'h300000;
    reg sys=0,sr=1,arm=0,run=0,pixel_clk=0,pixel_rst=1;
    always #10 sys=~sys;
    always #6.734 pixel_clk=~pixel_clk;
    integer sys_cycles=0;
    function automatic [15:0] memory_word(input [25:0] a);
        memory_word=a[15:0]^{a[23:16]^8'had,{6'b010110,a[25:24]}};
    endfunction
    wire [10:0] hcount;wire [9:0] vcount,source_x;wire [8:0] source_y,source_floor,look_y,look_index;
    wire frame_start,config_error,source_release,word_needed,look_needed;
    wire [15:0] frame_id,look_frame;
    wire [25:0] active_base,source_row_base,word_addr,look_addr;
    wire word_valid;wire [25:0] word_tag;wire [15:0] word_frame,word_data;
    wire hsync,vsync,de,underflow,pixel_miss,background_opaque;wire [7:0] r,g,b;
    wire vq,vr,vv,ve,vlast,vready,video_busy,frame_error,video_fault;
    wire [25:0] va;wire [5:0] vlen;wire [15:0] vd;
    wire protocol_fault; // declared before generate to avoid implicit scoped net
    wire sready,sv,se,slast;
    wire [15:0] sd;
    wire sprite_out_valid,sprite_look_valid,real_sprite_req,real_sprite_rsp_ready;
    wire [7:0] sprite_out_pixel;
    wire [15:0] sprite_out_frame,sprite_error_bits;
    wire [9:0] sprite_out_x,sprite_out_y,sprite_look_x;
    wire [8:0] sprite_look_y;
    wire [25:0] real_sprite_addr;
    wire [5:0] real_sprite_len;
    wire sprite_fault,sprite_deadline;
    reg [6:0] sprite_ra=0;reg [15:0] sprite_wd=0;reg sprite_wr=0;
    reg text_select=0,text_write=0,mode_select=0,mode_write=0,client_hold=0;
    reg [1:0] text_offset=0;reg mode_offset=0;
    reg [15:0] text_wdata=0,mode_wdata=0;
    wire [15:0] text_rdata,mode_rdata;
    wire out_hs,out_vs,out_de;
    wire [23:0] out_rgb;
    wire [10:0] text_h;
    wire [9:0] text_v;
    wire front_valid;
    generate if(SHARED) begin: joint
    atlas_720_shared_display #(.FONT_FILE(FONT_FILE)) display_path(
        .sys_clk(sys),.sys_rst(sr),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.client_hold(client_hold),
        .fb_base({1'b0,VIDEO_BASE}),.text_select(text_select),.text_write(text_write),.text_offset(text_offset),
        .text_wdata(text_wdata),.text_rdata(text_rdata),.mode_select(mode_select),.mode_write(mode_write),
        .mode_offset(mode_offset),.mode_wdata(mode_wdata),.mode_rdata(mode_rdata),
        .hcount(hcount),.vcount(vcount),.frame_start(frame_start),.frame_id(frame_id),.config_error(config_error),
        .active_base(active_base),.source_x(source_x),.source_y(source_y),.source_floor(source_floor),
        .source_release(source_release),.word_needed(word_needed),.word_addr(word_addr),
        .background_opaque(background_opaque),.underflow(underflow),.pixel_miss(pixel_miss),
        .sprite_valid(sprite_out_valid),.sprite_frame(sprite_out_frame),.sprite_x(sprite_out_x),
        .sprite_y(sprite_out_y[8:0]),.sprite_pixel(sprite_out_pixel),
        .sprite_look_valid(sprite_look_valid),.sprite_look_x(sprite_look_x),.sprite_look_y(sprite_look_y),
        .graphics_hs(hsync),.graphics_vs(vsync),.graphics_de(de),.graphics_rgb({r,g,b}),
        .text_h(text_h),.text_v(text_v),.text_front_valid(front_valid),
        .hs(out_hs),.vs(out_vs),.de(out_de),.rgb(out_rgb),
        .video_busy(video_busy),.frame_error(frame_error),.video_fault(video_fault),
        .mem_req_valid(vq),.mem_req_ready(vr),.mem_req_addr(va),.mem_req_len(vlen),
        .mem_rsp_valid(vv),.mem_rsp_ready(vready),.mem_rsp_data(vd),.mem_rsp_error(ve),
        .mem_rsp_last(vlast),.mem_protocol_fault(protocol_fault));
    initial begin
        wait(!pixel_rst);repeat(5000)@(posedge sys);#1;
        if(video_rsp==0)begin
            $display("prefetch startup frame=%0d cfg_error=%b frame_start=%b desc=%h desc_valid=%b active=%b state=%0d slot_ready=%b req=%b ready=%b rsp=%b fault=%b protocol=%b",
                frame_id,config_error,frame_start,display_path.pipeline.descriptor,display_path.pipeline.desc_valid,
                display_path.pipeline.prefetch.frame_active,display_path.pipeline.prefetch.state,display_path.pipeline.slot_start_ready,
                vq,vr,vv,video_fault,protocol_fault);
            $fatal(1,"no video words after 5000 sys cycles");
        end
    end
    end else begin: legacy_fixture
    atlas_854_scanout scan(.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.fb_base({1'b0,VIDEO_BASE}),
        .hcount(hcount),.vcount(vcount),.frame_start(frame_start),.frame_id(frame_id),.active_base(active_base),.config_error(config_error),
        .source_x(source_x),.source_y(source_y),.source_floor(source_floor),.source_row_base(source_row_base),.source_release(source_release),
        .word_needed(word_needed),.word_addr(word_addr),.look_needed(look_needed),.look_addr(look_addr),.look_y(look_y),.look_index(look_index),.look_frame(look_frame),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .sprite_valid(1'b0),.sprite_frame(16'd0),.sprite_x(10'd0),.sprite_y(9'd0),.sprite_pixel(8'd0),
        .hsync(hsync),.vsync(vsync),.de(de),.r(r),.g(g),.b(b),.underflow(underflow),.pixel_miss(pixel_miss),.background_opaque(background_opaque));
    atlas_854_pipeline pipe(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .frame_start(frame_start),.active_base(active_base),.frame_id(frame_id),.config_error(config_error),
        .source_y(source_y),.source_floor(source_floor),.source_release(source_release),.look_needed(look_needed),.look_y(look_y),.look_index(look_index),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .busy(video_busy),.frame_error(frame_error),.fault(video_fault),.mem_req_valid(vq),.mem_req_ready(vr),
        .mem_req_addr(va),.mem_req_len(vlen),.mem_rsp_valid(vv),.mem_rsp_ready(vready),.mem_rsp_data(vd),
        .mem_rsp_error(ve),.mem_rsp_last(vlast),.mem_protocol_fault(protocol_fault));
    assign {text_rdata,mode_rdata,text_h,text_v,front_valid,out_hs,out_vs,out_de,out_rgb}=0;
    end endgenerate
    generate if(REAL_SPRITES)begin: actual_sprites
        atlas_sprite_pipeline #(.NATIVE_854(1)) sprites(
          .sys_clk(sys),.sys_rst(sr),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
          .reg_addr(sprite_ra),.reg_wdata(sprite_wd),.reg_write(sprite_wr),.frame_start(frame_start),.frame_id(frame_id),
          .active_mode(1'b1),.config_error(config_error),.hcount(source_x),.vcount({1'b0,source_y}),
          .background_opaque(background_opaque),.native_current_valid(word_needed),.native_look_valid(sprite_look_valid),
          .native_look_x(sprite_look_x),.native_look_y({1'b0,sprite_look_y}),.native_first_active(hcount==0&&vcount==0),
          .sprite_valid(sprite_out_valid),.sprite_pixel(sprite_out_pixel),.sprite_frame(sprite_out_frame),
          .sprite_x(sprite_out_x),.sprite_y(sprite_out_y),.sys_fault(sprite_fault),.deadline_miss(sprite_deadline),
          .tile_errors(sprite_error_bits),.mem_req_valid(real_sprite_req),.mem_req_ready(sready),
          .mem_req_addr(real_sprite_addr),.mem_req_len(real_sprite_len),.mem_rsp_valid(sv),
          .mem_rsp_ready(real_sprite_rsp_ready),.mem_rsp_data(sd),.mem_rsp_error(se),.mem_rsp_last(slast));
    end else begin:no_real_sprites
        assign {sprite_out_valid,sprite_out_pixel,sprite_out_frame,sprite_out_x,sprite_out_y,
            sprite_fault,sprite_deadline,sprite_error_bits,real_sprite_req,real_sprite_rsp_ready,
            real_sprite_addr,real_sprite_len}=0;
    end endgenerate
    localparam integer FRAMES=SHARED?(CLIENT_RECOVERY?4:3):1;
    integer video_req=0,video_rsp=0,outputs=0,misses=0,raster_checks=0,releases=0;
    integer expected_addr=VIDEO_BASE,expected_len=0,row_offset=0;
    always @(posedge sys)if(!sr)begin
        if(vq&&vr)begin
            expected_len=427-row_offset;
            if(expected_len>32)expected_len=32;
            if(row_offset==0&&expected_len>32-(expected_addr%16))expected_len=32-(expected_addr%16);
            if(va!==26'(expected_addr)||vlen!=expected_len)$fatal(1,"independent video address/length mismatch");
            expected_addr<=(expected_addr+expected_len==VIDEO_BASE+204960)?VIDEO_BASE:expected_addr+expected_len;
            row_offset<=(row_offset+expected_len)==427?0:row_offset+expected_len;
            video_req<=video_req+1;
        end
        if(vv&&vready)begin
            if(ve||vd!==memory_word(VIDEO_BASE+26'(video_rsp%204960)))$fatal(1,"independent streamed video word check");
            video_rsp<=video_rsp+1;
        end
        if(video_fault||frame_error)$fatal(1,"actual video prefetch fault");
    end
    function automatic [23:0] rgb(input [7:0] c);
        rgb={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    task ck(input logic ok,input string msg);
        if(ok!==1'b1)$fatal(1,"%s h=%0d v=%0d",msg,hcount,vcount);
        else raster_checks=raster_checks+1;
    endtask
    // Real blitter writes a full existing 720x480 rectangle in a disjoint
    // backing region. Its geometry remains unchanged: this is load, not
    // a claim that the current blitter can already fill a 720p surface.
    reg [3:0] bra=0; reg [15:0] bwd=0; reg bwr=0;
    wire [15:0] bstat,bout,bdata,bd;
    wire [26:0] baddr;
    wire bq,bwe,bready,bdone,berr,birq,birqerr;
    wire bmq,bmr,bmw,bmv,bmready,bme,bmlast;
    wire [25:0] bma; wire [15:0] bmd;
    blitter #(.WIDE_720(!SHARED),.NATIVE_854(SHARED)) blit(.clk(sys),.rst(sr),.reg_addr(bra),.reg_wdata(bwd),.reg_write(bwr),.reg_rdata(bstat),
        .sdram_addr(baddr),.sdram_we(bwe),.sdram_wdata(bdata),.sdram_rdata(bout),.sdram_req(bq),
        .sdram_ready(bready),.sdram_ack(bdone),.sdram_error(berr),.irq_done(birq),.irq_error(birqerr));
    atlas_dma_word_bridge bridge(.clk(sys),.rst(sr),.dev_rst(1'b0),.dev_req(bq),.dev_ready(bready),
        .dev_addr(baddr),.dev_write(bwe),.dev_wdata(bdata),.dev_done(bdone),.dev_error(berr),.dev_rdata(bout),
        .mem_req_valid(bmq),.mem_req_ready(bmr),.mem_req_addr(bma),.mem_req_write(bmw),.mem_req_wdata(bmd),
        .mem_rsp_valid(bmv),.mem_rsp_ready(bmready),.mem_rsp_rdata(bd),.mem_rsp_error(bme));
    integer blit_accept=0,blit_complete=0,blit_irq=0;
    task bcfg(input [3:0] a,input [15:0] d);
        begin @(negedge sys);bra=a;bwd=d;bwr=1;@(posedge sys);@(negedge sys);bwr=0;end
    endtask
    always @(posedge sys) if(!sr)begin
        if(bmq&&bmr)begin
            if(!bmw||bma!==BLIT_BASE+26'(blit_accept)||bmd!==16'ha5a5)$fatal(1,"blitter command address/data");
            blit_accept<=blit_accept+1;
        end
        if(bmv&&bmready)begin
            if(bme||!bmlast)$fatal(1,"blitter response framing");
            blit_complete<=blit_complete+1;
        end
        if(birq)blit_irq<=blit_irq+1;
        if(birqerr||berr)$fatal(1,"blitter error");
    end

    // CPU-style one-word read master, plus 128 synthetic sprite tile
    // bursts (2048 words) during initial blanking; not a sprite compositor.
    reg cpending=0,spending=0;
    reg [25:0] ca=26'h180000,synthetic_sa=26'h280000,sprite_response_addr=0;
    wire cq=run&&LOAD==2&&!cpending;
    wire sq=REAL_SPRITES?real_sprite_req:(run&&LOAD==2&&!spending&&sprite_commands<128);
    wire [25:0] sa=REAL_SPRITES?real_sprite_addr:synthetic_sa;
    wire [5:0] slen=REAL_SPRITES?real_sprite_len:6'd16;
    wire srsp_ready=REAL_SPRITES?real_sprite_rsp_ready:1'b1;
    wire cr,cv,ce,clast;
    wire [15:0] cd;
    integer cpu_rsp=0,sprite_commands=0,sprite_words=0,sprite_left=0;
    always @(posedge sys) if(!sr)begin
        if(cq&&cr)cpending<=1;
        if(cv)begin
            if(!cpending||ce||!clast||cd!==memory_word(ca))$fatal(1,"CPU-style read mismatch");
            cpending<=0;ca<=ca+1'b1;cpu_rsp<=cpu_rsp+1;
        end
        if(sq&&sready)begin
            if(slen!=16||sa<26'h280000||sa>=26'h280800)$fatal(1,"sprite command range/length");
            spending<=1;sprite_commands<=sprite_commands+1;sprite_left<=slen;sprite_response_addr<=sa;
        end
        if(sv&&srsp_ready)begin
            if(!spending||se||slast!==(sprite_left==1)||sd!==memory_word(sprite_response_addr))$fatal(1,"sprite-load mismatch");
            synthetic_sa<=synthetic_sa+1'b1;sprite_response_addr<=sprite_response_addr+1'b1;
            sprite_words<=sprite_words+1;sprite_left<=sprite_left-1;
            if(slast)spending<=0;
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
        if(LOAD!=0)begin
        for(ch_setup=0;ch_setup<4;ch_setup=ch_setup+1)begin
            sound_wr(8'(16+ch_setup*6),16'(voice_base(ch_setup)));
            sound_wr(8'(17+ch_setup*6),16'(voice_base(ch_setup)>>16));
            sound_wr(8'(18+ch_setup*6),16'd65534);
            sound_wr(8'(19+ch_setup*6),16'd1042);
            sound_wr(8'(20+ch_setup*6),16'd128);
        end
        for(ch_setup=0;ch_setup<4;ch_setup=ch_setup+1)sound_wr(8'(21+ch_setup*6),1);
        end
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
    wire [25:0] ma; wire [15:0] md,rd; wire [5:0] mlen;
    atlas_mem_burst_arbiter #(.MASTERS(5),.MAX_BURST(32)) bus(
        .clk(sys),.rst(sr),.req_valid({sq,audio_req,vq,bmq,cq}),
        .req_ready({sready,audio_ready,vr,bmr,cr}),.req_addr({sa,audio_addr[25:0],va,bma,ca}),
        .req_write({3'b0,bmw,1'b0}),.req_wdata({48'b0,bmd,16'b0}),.req_len({slen,6'd1,vlen,6'd1,6'd1}),
        .rsp_valid({sv,audio_rsp,vv,bmv,cv}),.rsp_ready({srsp_ready,audio_rsp_ready,vready,bmready,1'b1}),
        .rsp_rdata({sd,audio_data,vd,bd,cd}),.rsp_error({se,audio_error,ve,bme,ce}),
        .rsp_last({slast,audio_last,vlast,bmlast,clast}),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_req_len(mlen),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re),
        .mem_rsp_last(rlast),.protocol_fault(protocol_fault));
    wire enabled,quiescent,config_rejected,port_reset_active;
    wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
    wire [255:0] av_writedata;wire [31:0] av_byteenable;
    reg [255:0] av_readdata=0,pending_data;
    reg av_readdatavalid=0,pending=0;
    integer delay_count=0,native_reads=0,native_video=0,native_writes=0,latency_min=1000000,latency_max=0;
    integer native_accept=0,native_expected_latency=0,latency;
    wire av_waitrequest=(sys_cycles%7>=1&&sys_cycles%7<=WAIT_CYCLES);
    generate if(PREFETCH) begin: pipelined
    atlas_hps_ddr_prefetch_guard backend(.clk(sys),.port_rst(sr),.hps_ready(1'b1),.cfg_verified(1'b1),
        .enable_request(arm),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),
        .enabled(enabled),.quiescent(quiescent),.config_rejected(config_rejected),.port_reset_active(port_reset_active),
        .req_valid(mq),.req_ready(mr),.req_addr(ma),.req_write(mw),.req_wdata(md),.req_len(mlen),
        .rsp_valid(rv),.rsp_ready(rr),.rsp_data(rd),.rsp_error(re),.rsp_last(rlast),
        .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),
        .av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),
        .av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
    end else begin: serialized
    atlas_hps_ddr_guard backend(.clk(sys),.port_rst(sr),.hps_ready(1'b1),.cfg_verified(1'b1),
        .enable_request(arm),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),
        .enabled(enabled),.quiescent(quiescent),.config_rejected(config_rejected),.port_reset_active(port_reset_active),
        .req_valid(mq),.req_ready(mr),.req_addr(ma),.req_write(mw),.req_wdata(md),.req_len(mlen),
        .rsp_valid(rv),.rsp_ready(rr),.rsp_data(rd),.rsp_error(re),.rsp_last(rlast),
        .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),
        .av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),
        .av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
    end endgenerate
    always @(posedge sys) begin
        av_readdatavalid<=0;
        if(sr)begin sys_cycles<=0;pending<=0;end
        else begin
            sys_cycles<=sys_cycles+1;
            if(config_rejected||protocol_fault||(rv&&rr&&re))$fatal(1,"guard/arbiter/protocol fault");
            if(pending)begin
                if(delay_count==0)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
                else delay_count<=delay_count-1;
            end
            if(av_readdatavalid)begin
                latency=sys_cycles-native_accept;
                if(latency!=native_expected_latency)$fatal(1,"independent read latency");
                if(latency<latency_min)latency_min<=latency;
                if(latency>latency_max)latency_max<=latency;
            end
            if((av_read||av_write)&&!av_waitrequest)begin
                if(!enabled||pending||av_read==av_write||av_burstcount!=1||
                   av_address<27'h0400000||av_address>=27'h0800000)$fatal(1,"invalid native command");
                if(av_read)begin
                    if(av_byteenable!=32'hffffffff)$fatal(1,"native read mask");
                    native_reads<=native_reads+1;
                    if(bus.owner==2)native_video<=native_video+1;
                    for(integer lane=0;lane<16;lane=lane+1)
                        pending_data[lane*16+:16]=memory_word(26'((av_address-27'h0400000)*16+lane));
                    pending<=1;delay_count<=READ_DELAY+(sys_cycles%7);
                    native_accept<=sys_cycles;native_expected_latency<=READ_DELAY+(sys_cycles%7)+2;
                end else begin
                    if(bus.owner!=1||av_address!==27'h0400000+27'((BLIT_BASE+native_writes)/16)||
                       av_byteenable!==(32'h3<<((native_writes%16)*2))||
                       av_writedata[(native_writes%16)*16+:16]!==16'ha5a5)
                        $fatal(1,"native blitter write address/mask/data");
                    native_writes<=native_writes+1;
                end
            end
        end
    end
    // Independent native glyph oracle; stage one complete frame via
    // actual guest MMIO, not RAM pokes. First visible frame is black:
    // commit made before pixel reset release needs synchronizer latency.
    reg [11:0] font[0:8191];
    generate if(SHARED)begin: oracle_font
      initial $readmemh(FONT_FILE,font);
    end endgenerate
    task text_wr(input [1:0] a,input [15:0] d);
      begin @(negedge sys);text_select=1;text_write=1;text_offset=a;text_wdata=d;
        @(posedge sys);@(negedge sys);text_write=0;text_select=0;end
    endtask
    task text_rd(input [1:0] a,input [15:0] expected);
      begin @(negedge sys);text_offset=a;text_select=1;#1;
        ck(text_rdata===expected,"real text MMIO status/count");
        @(negedge sys);text_select=0;end
    endtask
    task mode_wr(input [15:0] d);
      begin @(negedge sys);mode_select=1;mode_offset=0;mode_write=1;mode_wdata=d;
        @(posedge sys);@(negedge sys);mode_write=0;mode_select=0;end
    endtask
    task mode_rd(input [15:0] expected);
      begin @(negedge sys);mode_select=1;mode_offset=1;#1;
        ck(mode_rdata===expected,"actual display source status");
        @(negedge sys);mode_select=0;end
    endtask
    // Request graphics during the second active raster. Source cannot
    // change midframe; active mode becomes visible only at next VBlank.
    initial if(SHARED)begin
      wait(!pixel_rst);wait(frame_id==2&&vcount==100&&hcount==500);
      mode_rd(16'h8000);mode_wr(1);mode_rd(16'h8001);
      wait(vcount==719&&hcount==1000);mode_rd(16'h8001);
      wait(frame_id==3&&vcount==721&&hcount==100);mode_rd(16'h8004);
      if(CLIENT_RECOVERY)begin
         wait(frame_id==3&&vcount==100&&hcount==500);@(negedge sys);client_hold=1;
         mode_rd(0);
         wait(frame_id==4&&vcount==721&&hcount==100);@(negedge sys);client_hold=0;
         mode_rd(16'h8000);
      end
    end
    function automatic integer sprite_xpos(input integer n);
        sprite_xpos=n<2?80+n*8:(n==15?846:600+(n-2)*16);
    endfunction
    function automatic integer sprite_ypos(input integer n);
        sprite_ypos=n<2?80:(n==15?474:32);
    endfunction
    task sprcfg(input [6:0] a,input [15:0] d);
      begin @(negedge sys);sprite_ra=a;sprite_wd=d;sprite_wr=1;
        @(posedge sys);@(negedge sys);sprite_wr=0;end
    endtask
    integer fl,x,y,sx,sy,fr;reg [15:0] data;reg [7:0] colour;reg active;
    integer sn,sdx,sdy,stx,sty,sprite_hits=0;reg found_sprite;reg [15:0] tile_word;reg [7:0] tile_pixel;
    reg [7:0] text_colour,selected_colour;reg [26:0] exp0=0,exp1=0,exp2=0;
    integer text_pixels=0,gfx_pixels=0,blank_pixels=0;
    reg [11:0] glyph;integer gx,gy,cell_index;reg [7:0] char_code;
    initial begin
        if((PREFETCH!=0&&PREFETCH!=1)||LOAD<0||LOAD>2||READ_DELAY<0||READ_DELAY>128||WAIT_CYCLES<0||WAIT_CYCLES>6)$fatal(1,"bad fixture parameters");
        repeat(4)@(posedge sys);@(negedge sys);sr=0;arm=1;@(posedge sys);@(negedge sys);arm=0;
        if(LOAD!=0)begin
            bcfg(2,BLIT_BASE[15:0]);bcfg(3,{6'b0,BLIT_BASE[25:16]});
            bcfg(4,SHARED?854:720);bcfg(5,480);bcfg(6,16'ha5);bcfg(8,1);bcfg(9,1);
        end
        if(REAL_SPRITES)begin
            for(integer n=0;n<16;n=n+1)begin
                sprcfg(7'(n*8),16'(sprite_xpos(n)));sprcfg(7'(n*8+1),16'(sprite_ypos(n)));
                sprcfg(7'(n*8+2),16'(n*128));sprcfg(7'(n*8+3),16'h0028);
                sprcfg(7'(n*8+4),{12'b0,n[0],n[1],n[0],1'b1});sprcfg(7'(n*8+5),0);
            end
        end
        if(SHARED)begin
            text_rd(1,1);
            if(CLIENT_RECOVERY)begin
                text_wr(0,1);text_wr(2,16'h1e58);text_rd(3,1);
                @(negedge sys);client_hold=1;text_rd(1,0);
                repeat(4)@(posedge sys);@(negedge sys);client_hold=0;
                text_rd(1,1);text_rd(3,0);
            end
            text_wr(0,1);
            for(integer i=0;i<3604;i=i+1)text_wr(2,{8'h1e,8'(65+i%26)});
            text_rd(3,3604);text_wr(0,2);text_rd(1,4);
        end
        @(negedge sys);run=1;@(negedge pixel_clk);pixel_rst=0;
        for(fr=0;fr<FRAMES;fr=fr+1)for(fl=0;fl<750;fl=fl+1)begin
            y=(fl+720)%750;
            for(x=0;x<1650;x=x+1)begin
                @(posedge pixel_clk);
                ck(hcount==x&&vcount==y,"exact raster");
                active=x<1280&&y<720;colour=0;
                if(source_release)releases=releases+1;
                if(active)begin
                    sx=x*427/640;sy=y*2/3;data=memory_word(VIDEO_BASE+26'(sy*427+sx/2));
                    colour=sx%2?data[7:0]:data[15:8];
                    if(REAL_SPRITES)begin
                        found_sprite=0;
                        for(sn=0;sn<16;sn=sn+1)begin
                            sdx=sx-sprite_xpos(sn);sdy=sy-sprite_ypos(sn);
                            if(!found_sprite&&sdx>=0&&sdx<16&&sdy>=0&&sdy<16&&(!(sn%2)||colour==0))begin
                                stx=(sn%2)?15-sdx:sdx;sty=((sn/2)%2)?15-sdy:sdy;
                                tile_word=memory_word(26'h280000+26'(sn*128+sty*8+stx/2));
                                tile_pixel=stx%2?tile_word[7:0]:tile_word[15:8];
                                if(tile_pixel!=0)begin colour=tile_pixel;found_sprite=1;end
                            end
                        end
                        if(found_sprite)sprite_hits=sprite_hits+1;
                        ck(sprite_out_valid==found_sprite,"actual shared-bus sprite hit/priority");
                        ck(!sprite_fault&&!sprite_deadline&&sprite_error_bits==0,"no real sprite cache deadline/error");
                    end
                    ck(source_x==sx&&source_y==sy&&word_addr==VIDEO_BASE+sy*427+sx/2,"exact source address");
                    outputs=outputs+1;
                end
                if(SHARED)begin
                    ck(text_h==x&&text_v==y,"shared native and graphics raster phase");
                    text_colour=0;
                    if(active&&(fr==1||fr==3))begin
                        text_colour=8'h02;
                        if(x>=4&&x<1276&&y>=3&&y<717)begin
                            gx=(x-4)%12;gy=(y-3)%21;cell_index=((y-3)/21)*106+(x-4)/12;
                            char_code=8'(65+cell_index%26);glyph=font[char_code*32+gy];
                            text_colour=glyph[11-gx]?8'hfc:8'h02;
                        end
                    end
                    selected_colour=fr==2?colour:text_colour;
                    exp2=exp1;exp1=exp0;
                    exp0={x>=1390&&x<1430,y>=725&&y<730,active,rgb(selected_colour)};
                    if(active)begin
                        if(fr==0)blank_pixels=blank_pixels+1;
                        else if(fr==1||fr==3)text_pixels=text_pixels+1;
                        else gfx_pixels=gfx_pixels+1;
                    end
                end
                #1;
                if(SHARED)begin
                    if({out_hs,out_vs,out_de,out_rgb}!==exp2)
                        $display("selected mismatch fr=%0d x=%0d y=%0d expected=%h actual=%h raw=%h miss=%b prior_misses=%0d frame=%0d video_rsp=%0d",
                            fr,x,y,exp2,{out_hs,out_vs,out_de,out_rgb},{r,g,b},pixel_miss,misses,frame_id,video_rsp);
                    ck({out_hs,out_vs,out_de,out_rgb}===exp2,"full common selected pixel and sync");
                end
                ck(de==active&&hsync==(x>=1390&&x<1430)&&vsync==(y>=725&&y<730),"CEA raster outputs");
                if(pixel_miss)misses=misses+1;
                ck({r,g,b}==rgb(pixel_miss?8'd0:colour),"independent exact pixel");
            end
        end
        ck(!underflow&&misses==0&&outputs==921600*FRAMES&&releases==480*FRAMES,"complete miss-free 854 frame");
        ck(video_req==6720*FRAMES&&video_rsp==204960*FRAMES&&native_video==13260*FRAMES,"exact logical and native video traffic");
        ck(LOAD==0||(audio_checks>=1000&&blit_complete>0),"actual PCM and blitter progress");
        ck(LOAD!=2||(cpu_rsp>0&&sprite_words==2048*(REAL_SPRITES?FRAMES:1)),"CPU and sprite load progress");
        if(REAL_SPRITES)begin ck(sprite_hits>5000&&sprite_commands==128*FRAMES,"real sprite tiles every frame");
            $display("PASS real sprite shared-bus hits=%0d words=%0d",sprite_hits,sprite_words);end
        if(SHARED)begin
            ck(blank_pixels==921600&&text_pixels==921600*(CLIENT_RECOVERY?2:1)&&gfx_pixels==921600&&front_valid,"three complete source frames");
            ck(LOAD==0||blit_complete>0,"new 854 blitter shares bus");
            $display("PASS shared native 720p raster blank=%0d text=%0d graphics=%0d",blank_pixels,text_pixels,gfx_pixels);
        end
        $display("PASS 854 DDR raster D=%0d W=%0d load=%0d prefetch=%0d checks=%0d pixels=%0d misses=%0d releases=%0d video_req=%0d video_words=%0d video_native=%0d blit=%0d cpu=%0d sprites=%0d pcm=%0d latency=%0d..%0d",
            READ_DELAY,WAIT_CYCLES,LOAD,PREFETCH,raster_checks,outputs,misses,releases,video_req,video_rsp,native_video,blit_complete,cpu_rsp,sprite_words,audio_checks,latency_min,latency_max);
        $finish;
    end
    initial begin #80000000;$fatal(1,"line budget watchdog");end
endmodule

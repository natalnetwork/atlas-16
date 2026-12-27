`timescale 1ns/1ps
// Admission experiment, not a 720p display controller. Actual DDR guard,
// bounded arbiter, four PCM voices and existing 720x480 blitter. Model a
// two- or three-row store with a line-start deadline; retain late work rather than
// hiding misses by skipping rows. No physical PHY timing claim.
module tb_ddr_video_line_budget #(
    parameter integer PROFILE=60, READ_DELAY=4, WAIT_CYCLES=2, LOAD=2, PREFETCH=0, SLOTS=2
);
    localparam integer WORDS=PROFILE==48?360:PROFILE==54?427:640, ROWS=(PROFILE==48||PROFILE==54)?480:720;
    localparam integer OUT_ROWS=PROFILE==54?720:ROWS;
    localparam integer BLANK=PROFILE==48?45:30;
    // 50 MHz sys clocks per total raster line: 858/27MHz or
    // 1650/74.25MHz (60 Hz), 3300/74.25MHz (30 Hz).
    localparam integer LINE_NUM=PROFILE==48?14300:(PROFILE==60||PROFILE==54)?10000:20000;
    localparam integer RUN_CYCLES=((OUT_ROWS+BLANK)*LINE_NUM+8)/9;
    localparam [25:0] VIDEO_BASE=26'h200000, BLIT_BASE=26'h300000;
    reg sys=0,sr=1,arm=0,run=0;
    always #10 sys=~sys;
    integer sys_cycles=0,elapsed=0;
    function automatic integer deadline(input integer row);
        // Fallback 854x480 source is sampled into a standard 720p60
        // physical raster. Output y maps to floor(2*y/3), so source row r
        // first appears at ceil(3*r/2). No scaler is implemented here.
        deadline=((BLANK+(PROFILE==54?(3*row+1)/2:row))*LINE_NUM+8)/9;
    endfunction
    function automatic [15:0] memory_word(input [25:0] a);
        memory_word=a[15:0]^{a[23:16]^8'had,{6'b010110,a[25:24]}};
    endfunction
    integer row=0,word_offset=0,received=0,on_time=0,video_req=0,video_rsp=0;
    integer min_slack=2147483647,max_late=0,slack;
    integer display_row,out_row;
    reg vpending=0; reg [5:0] vleft=0;
    wire vq,vr,vv,ve,vlast;
    wire [25:0] va=VIDEO_BASE+26'(row*WORDS+word_offset);
    wire [5:0] vlimit=word_offset==0?6'd32-{2'b0,va[3:0]}:6'd32;
    wire [5:0] vlen=(WORDS-word_offset)>vlimit?vlimit:6'(WORDS-word_offset);
    wire [15:0] vd;
    always_comb begin
        out_row=elapsed<deadline(0)?-1:((elapsed*9-BLANK*LINE_NUM)/LINE_NUM);
        display_row=out_row<0?-1:PROFILE==54?(2*out_row)/3:out_row;
    end
    // The logical slots initially prefill in vertical blanking.
    // Once scanning begins, release the previous row at the next line start.
    assign vq=run&&!vpending&&row<ROWS&&row<=(display_row<0?SLOTS-1:display_row+SLOTS-1);
    always @(posedge sys) if(!sr&&run)begin
        elapsed<=elapsed+1;
        if(vq&&vr)begin
            if(vlen==0||vlen>32||word_offset+vlen>WORDS)$fatal(1,"invalid logical video burst");
            vpending<=1;vleft<=vlen;video_req<=video_req+1;
        end
        if(vv)begin
            if(!vpending||ve||vlast!==(vleft==1)||vd!==memory_word(va))
                $fatal(1,"video address/data/framing failure");
            video_rsp<=video_rsp+1;vleft<=vleft-1'b1;
            if(vlast)vpending<=0;
            if(word_offset==WORDS-1)begin
                if(!vlast)$fatal(1,"burst crossed row");
                received<=received+1;
                slack=deadline(row)-elapsed-1;
                if(slack>=0)on_time<=on_time+1;
                if(slack<min_slack)min_slack<=slack;
                if(slack<0&&-slack>max_late)max_late<=-slack;
                row<=row+1;word_offset<=0;
            end else word_offset<=word_offset+1;
        end
    end

    // Real blitter writes a full existing 720x480 rectangle in a disjoint
    // backing region. Its geometry remains unchanged: this is load, not
    // a claim that the current blitter can already fill a 720p surface.
    reg [3:0] bra=0; reg [15:0] bwd=0; reg bwr=0;
    wire [15:0] bstat,bout,bdata,bd;
    wire [26:0] baddr;
    wire bq,bwe,bready,bdone,berr,birq,birqerr;
    wire bmq,bmr,bmw,bmv,bmready,bme,bmlast;
    wire [25:0] bma; wire [15:0] bmd;
    blitter #(.WIDE_720(1)) blit(.clk(sys),.rst(sr),.reg_addr(bra),.reg_wdata(bwd),.reg_write(bwr),.reg_rdata(bstat),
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
    reg [25:0] ca=26'h180000,sa=26'h280000;
    wire cq=run&&LOAD==2&&!cpending, sq=run&&LOAD==2&&!spending&&sprite_commands<128;
    wire cr,cv,ce,clast,sready,sv,se,slast;
    wire [15:0] cd,sd;
    integer cpu_rsp=0,sprite_commands=0,sprite_words=0,sprite_left=0;
    always @(posedge sys) if(!sr)begin
        if(cq&&cr)cpending<=1;
        if(cv)begin
            if(!cpending||ce||!clast||cd!==memory_word(ca))$fatal(1,"CPU-style read mismatch");
            cpending<=0;ca<=ca+1'b1;cpu_rsp<=cpu_rsp+1;
        end
        if(sq&&sready)begin spending<=1;sprite_commands<=sprite_commands+1;sprite_left<=16;end
        if(sv)begin
            if(!spending||se||slast!==(sprite_left==1)||sd!==memory_word(sa))$fatal(1,"sprite-load mismatch");
            sa<=sa+1'b1;sprite_words<=sprite_words+1;sprite_left<=sprite_left-1;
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
    wire protocol_fault;
    atlas_mem_burst_arbiter #(.MASTERS(5),.MAX_BURST(32)) bus(
        .clk(sys),.rst(sr),.req_valid({sq,audio_req,vq,bmq,cq}),
        .req_ready({sready,audio_ready,vr,bmr,cr}),.req_addr({sa,audio_addr[25:0],va,bma,ca}),
        .req_write({3'b0,bmw,1'b0}),.req_wdata({48'b0,bmd,16'b0}),.req_len({6'd16,6'd1,vlen,6'd1,6'd1}),
        .rsp_valid({sv,audio_rsp,vv,bmv,cv}),.rsp_ready({1'b1,audio_rsp_ready,1'b1,bmready,1'b1}),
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
    initial begin
        if((SLOTS!=2&&SLOTS!=3)||(PREFETCH!=0&&PREFETCH!=1)||!(PROFILE==48||PROFILE==54||PROFILE==60||PROFILE==30)||LOAD<0||LOAD>2||READ_DELAY<0||READ_DELAY>128||WAIT_CYCLES<0||WAIT_CYCLES>6)$fatal(1,"bad fixture parameters");
        repeat(4) @(posedge sys);@(negedge sys);sr=0;arm=1;@(posedge sys);@(negedge sys);arm=0;
        if(LOAD!=0)begin
            bcfg(2,BLIT_BASE[15:0]);bcfg(3,{6'b0,BLIT_BASE[25:16]});
            bcfg(4,720);bcfg(5,480);bcfg(6,16'ha5);bcfg(8,1);bcfg(9,1);
        end
        @(negedge sys);run=1;
        wait(elapsed==RUN_CYCLES);@(negedge sys);
        if(on_time>received||received>ROWS||video_rsp!=received*WORDS+word_offset||
           blit_complete>native_writes||native_writes>blit_accept||
           (LOAD!=0 && (audio_checks<1000||blit_complete==0))||
           (LOAD==2&&(cpu_rsp==0||sprite_words!=2048)))
            $fatal(1,"incomplete/inconsistent experiment");
        if(on_time==ROWS && (video_req!=ROWS*((WORDS+31)/32)||video_rsp!=ROWS*WORDS||native_video!=(PROFILE==54?13260:ROWS*((WORDS+15)/16))))
            $fatal(1,"full-frame video traffic mismatch");
        $display("LINE BACKEND prefetch=%0d",PREFETCH);
        $display("LINE BUFFER slots=%0d",SLOTS);
        $display("LINE BUDGET profile=%0d D=%0d W=%0d load=%0d rows=%0d ontime=%0d complete=%0d missed=%0d slack_min=%0d late_max=%0d video_req=%0d video_words=%0d video_native=%0d blit_done=%0d blit_writes=%0d blit_irq=%0d cpu_reads=%0d sprite_words=%0d pcm_checks=%0d latency=%0d..%0d cycles=%0d",
            PROFILE,READ_DELAY,WAIT_CYCLES,LOAD,ROWS,on_time,received,ROWS-on_time,min_slack,max_late,
            video_req,video_rsp,native_video,blit_complete,native_writes,blit_irq,cpu_rsp,sprite_words,audio_checks,latency_min,latency_max,RUN_CYCLES);
        $finish;
    end
    initial begin #40000000;$fatal(1,"line budget watchdog");end
endmodule

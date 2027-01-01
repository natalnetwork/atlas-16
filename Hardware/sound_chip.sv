// Atlas-16 original PSG + four unsigned 8-bit PCM voices and receive-only
// MIDI. PCM DMA is a valid/ready read master; stable ownership by a
// four-voice round-robin single-word arbiter. 50 MHz system-clock domain.
// Signed 16-bit mix for HDMI I2S transport; duplicate mono mix to L/R
// (no panning claim). Legacy sigma-delta outputs retained for boards
// with independent audio pins; XSD v2.5 reserves the entire GPIO0 header.
module sound_chip #(parameter integer CLOCK_HZ=50_000_000) (
    input logic clk,rst,
    input logic [7:0] reg_addr,
    input logic [15:0] reg_data,
    input logic reg_write,reg_read_strobe,
    output logic [15:0] reg_read,
    output logic [26:0] sdram_addr,
    input logic [15:0] sdram_data,
    output logic sdram_req,
    input logic sdram_ready,sdram_ack,sdram_error,
    output logic sdram_rsp_ready,
    input logic midi_rx,
    output logic audio_l,audio_r,
    output logic [15:0] mix_left,mix_right,
    output logic irq_refill,irq_fault,irq_midi
);
    // Only writable canonical registers, single driver. MIDI mailbox
    // and PCM status are read from dedicated device state, not mirrors.
    logic [15:0] regs[0:39];
    integer r;
    always_ff @(posedge clk)begin
        if(rst)for(r=0;r<40;r=r+1)regs[r]<=0;
        else if(reg_write&&(reg_addr<4||(reg_addr>=16&&reg_addr<=39)))begin
            if(reg_addr==21||reg_addr==27||reg_addr==33||reg_addr==39)
                regs[reg_addr]<={14'b0,reg_data[1],1'b0};
            else regs[reg_addr]<=reg_data;
        end
    end
    wire [3:0] voice_active,voice_busy,voice_valid,voice_strobe;
    wire [3:0] voice_fault_event,voice_refill_event,voice_fault,voice_done;
    wire [7:0] voice_sample[0:3];
    wire [3:0] vreq,vready,vvalid,vrspready,verror;
    wire [4*26-1:0] vaddr;
    wire [4*16-1:0] vdata;
    wire [25:0] pcm_mem_addr;
    wire unused_write;
    wire [15:0] unused_wdata;
    genvar ch;
    generate for(ch=0;ch<4;ch=ch+1)begin : voices
        localparam integer BASE=16+6*ch;
        wire ctrl_we=reg_write&&reg_addr==8'(BASE+5);
        atlas_pcm_voice pcm(.clk(clk),.rst(rst),.start(ctrl_we&&reg_data[0]),
            .stop(ctrl_we&&!reg_data[0]),.clear_status(reg_write&&reg_addr==44&&reg_data[ch]),
            .cfg_addr({|regs[BASE+1][15:10],regs[BASE+1][9:0],regs[BASE]}),.cfg_len(regs[BASE+2]),.cfg_rate(regs[BASE+3]),
            .cfg_loop(reg_data[1]),.active(voice_active[ch]),.busy(voice_busy[ch]),
            .sample_valid(voice_valid[ch]),.sample_strobe(voice_strobe[ch]),.sample(voice_sample[ch]),
            .refill_event(voice_refill_event[ch]),.fault_event(voice_fault_event[ch]),
            .fault_sticky(voice_fault[ch]),.done_sticky(voice_done[ch]),
            .mem_req_valid(vreq[ch]),.mem_req_ready(vready[ch]),.mem_req_addr(vaddr[ch*26+:26]),
            .mem_rsp_valid(vvalid[ch]),.mem_rsp_ready(vrspready[ch]),.mem_rsp_data(vdata[ch*16+:16]),
            .mem_rsp_error(verror[ch]));
    end endgenerate
    atlas_mem_arbiter #(.MASTERS(4)) pcm_bus(.clk(clk),.rst(rst),
        .req_valid(vreq),.req_ready(vready),.req_addr(vaddr),.req_write(4'b0),.req_wdata(64'b0),
        .rsp_valid(vvalid),.rsp_ready(vrspready),.rsp_rdata(vdata),.rsp_error(verror),
        .mem_req_valid(sdram_req),.mem_req_ready(sdram_ready),.mem_req_addr(pcm_mem_addr),
        .mem_req_write(unused_write),.mem_req_wdata(unused_wdata),
        .mem_rsp_valid(sdram_ack),.mem_rsp_ready(sdram_rsp_ready),.mem_rsp_rdata(sdram_data),.mem_rsp_error(sdram_error));
    assign sdram_addr={1'b0,pcm_mem_addr};
    assign irq_refill=|voice_refill_event;
    assign irq_fault=|voice_fault_event;

    wire [7:0] midi_data;
    wire midi_ready,midi_framing,midi_overrun;
    atlas_midi_rx #(.CLOCKS_PER_BIT(CLOCK_HZ/31250)) midi(.clk(clk),.rst(rst),.rx(midi_rx),
        .data_read(reg_read_strobe&&reg_addr==48),.status_read(reg_read_strobe&&reg_addr==49),
        .data(midi_data),.ready(midi_ready),.framing_error(midi_framing),
        .overrun(midi_overrun),.event_pulse(irq_midi));

    always_comb begin
        reg_read=0;
        if(reg_addr<4||(reg_addr>=16&&reg_addr<=39))reg_read=regs[reg_addr];
        for(integer ch=0;ch<4;ch=ch+1)begin
            if(reg_addr==8'(21+6*ch))reg_read={14'b0,regs[21+6*ch][1],voice_active[ch]};
            if(reg_addr==8'(40+ch))reg_read={12'b0,voice_fault[ch],voice_done[ch],voice_busy[ch],voice_active[ch]};
        end
        if(reg_addr==48)reg_read={8'b0,midi_data};
        if(reg_addr==49)reg_read={12'b0,midi_overrun,midi_framing,1'b0,midi_ready};
    end

    logic [15:0] sq_count[0:1];
    logic [1:0] sq_phase;
    genvar sq;
    generate for(sq=0;sq<2;sq=sq+1)begin : psg
        always_ff @(posedge clk)begin
            if(rst||regs[sq*2]==0)begin sq_count[sq]<=0;sq_phase[sq]<=0;end
            else if(sq_count[sq]==0)begin sq_count[sq]<=regs[sq*2]-16'd1;sq_phase[sq]<=~sq_phase[sq];end
            else sq_count[sq]<=sq_count[sq]-16'd1;
        end
    end endgenerate

    // Signed centered PCM x live volume / 8. Each voice spans roughly
    // +/-4080; each square voice +/-3840; max mix magnitude < 32768.
    wire signed [8:0] centered[0:3];
    wire signed [8:0] pcm_volume[0:3];
    wire signed [17:0] product[0:3];
    genvar v;
    generate for(v=0;v<4;v=v+1)begin : scale
        assign centered[v]=$signed({1'b0,voice_sample[v]})-9'sd128;
        assign pcm_volume[v]=$signed({1'b0,regs[20+6*v][7:0]});
        assign product[v]=centered[v]*pcm_volume[v];
    end endgenerate
    logic signed [18:0] mix_sum;
    logic signed [18:0] square_amp;
    always_comb begin
        mix_sum=0;square_amp=0;
        for(integer sq=0;sq<2;sq=sq+1)begin
            square_amp=$signed({7'b0,regs[sq*2+1][3:0],8'b0});
            if(regs[sq*2]!=0)mix_sum=mix_sum+(sq_phase[sq]?square_amp:-square_amp);
        end
        for(integer ch=0;ch<4;ch=ch+1)
            if(voice_valid[ch])mix_sum=mix_sum+($signed(product[ch])>>>3);
        mix_left=mix_sum[15:0];mix_right=mix_sum[15:0];
    end
    logic [16:0] sigma_acc;
    wire [15:0] pwm_level=mix_left^16'h8000;
    always_ff @(posedge clk)begin
        if(rst)begin sigma_acc<=0;audio_l<=0;audio_r<=0;end
        else begin
            sigma_acc<={1'b0,sigma_acc[15:0]}+{1'b0,pwm_level};
            audio_l<=sigma_acc[16];audio_r<=sigma_acc[16];
        end
    end
endmodule

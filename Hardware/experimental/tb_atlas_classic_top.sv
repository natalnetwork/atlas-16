`timescale 1ns/1ps
// Source-only full Atlas core; protected Classic transport has its own
// logical conduit. No physical HPS aperture assigned.
module tb_atlas_classic_top #(parameter FONT_FILE="atlas_native12x21.hex");
    localparam integer ADDR_WIDTH=17;
    localparam integer PAGE_COUNT_WIDTH=4;
    localparam integer BANK_WIDTH=PAGE_COUNT_WIDTH-1;
    logic clk=0;always #11.111 clk=~clk;
    logic rst=1,lease_valid=0,req_valid=0,rsp_ready=0;
    wire req_ready,rsp_valid;
    logic [3:0] req_opcode=0;
    logic [31:0] req_epoch=0,req_sequence=0;
    logic [PAGE_COUNT_WIDTH-1:0] req_pages=0;
    logic [ADDR_WIDTH-1:0] req_address=0;
    logic [15:0] req_word=0;
    logic [255:0] req_digest=0;
    wire [31:0] capability,current_epoch,next_sequence,rsp_epoch,rsp_sequence;
    wire [3:0] phase,rsp_code;
    wire [15:0] rsp_word;
    wire [255:0] verified_digest;
    wire host_hold;
    wire [4:0] load_cmd;
    wire [PAGE_COUNT_WIDTH-1:0] load_pages;
    wire [ADDR_WIDTH-1:0] load_addr;
    wire [15:0] load_data;
    wire image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
    wire [ADDR_WIDTH-1:0] written_words,verified_words;
    wire [15:0] verified_read_data;
    wire [PAGE_COUNT_WIDTH-1:0] published_pages;


    logic classic_mode;
    reg [1:0] board_key=2'b10;
    reg [3:0] sw=0;
    reg pixel=0;always #6.734 if(!host_hold)pixel=~pixel;
    reg [255:0] trusted_digest;
    wire verified_pin_match;
    atlas_classic_transport transport(.*);
    assign classic_mode=!dut.hack_plus;
    reg [15:0] classic_key=16'h0041;reg key_valid=1;
    reg native_hold=0;reg [4:0] native_cmd=0;
    reg [4:0] legacy_addr=0;reg [31:0] legacy_data=0;reg legacy_write=0;
    wire mode_ready,owner_live,grant_active,file_active,armed,echo_scope,audio_enable;
    reg [15:0] fixture[0:32767];
    atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.CLASSIC_OVERLAY_CANDIDATE(1),
        .FILE_DOCUMENT_CANDIDATE(1),.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_SECTOR_STORE(1),
        .TYPED_HID(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.SYSTEM_CLOCK_HZ(45000000),.NATIVE_FONT_FILE(FONT_FILE)) dut(
        .CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pixel),.CLOCK_720P_LOCKED(1'b1),
        .KEY(board_key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .HPS_LW_ADDR(legacy_addr),.HPS_LW_WDATA(legacy_data),.HPS_LW_WRITE(legacy_write),.HPS_LW_READ(1'b0),
        .OVERLAY_HOST_HOLD(native_hold),.OVERLAY_LOAD_CMD(native_cmd),.OVERLAY_LOAD_PAGES(4'd8),.OVERLAY_LOAD_ADDR(17'd0),.OVERLAY_LOAD_DATA(16'hbeef),
        .CLASSIC_HOST_HOLD(host_hold),.CLASSIC_LOAD_CMD(load_cmd),.CLASSIC_LOAD_PAGES(load_pages),.CLASSIC_LOAD_ADDR(load_addr),.CLASSIC_LOAD_DATA(load_data),
        .CLASSIC_ROM_TRUSTED(verified_pin_match),.CLASSIC_HID_KEY(classic_key),.CLASSIC_HID_VALID(key_valid),
        .OVERLAY_IMAGE_READY(image_ready),.OVERLAY_CPU_BLOCKED(cpu_blocked),.OVERLAY_LOAD_ACTIVE(load_active),.OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),
        .OVERLAY_WRITTEN_WORDS(written_words),.OVERLAY_VERIFIED_WORDS(verified_words),.OVERLAY_VERIFIED_DATA(verified_read_data),.OVERLAY_PUBLISHED_PAGES(published_pages),
        .FILE_ROM_TRUSTED(1'b1),.FILE_H_CLK(clk),.FILE_H_ACCESS(1'b0),.FILE_OWNER_ENABLED(1'b1),.FILE_OWNER_RECOVERED(1'b1),
        .FILE_OWNER_BOOT(64'd1),.FILE_OWNER_LEASE(64'd1),.FILE_OWNER_ID(16'd1),
        .FILE_DOC_CODE_PROTECTED(1'b1),.FILE_ADW_H_ACCESS(1'b0),.FILE_AFSB_READ(1'b0),.FILE_AFSB_WRITE(1'b0),
        .FILE_AFGE_READ(1'b0),.FILE_AFGE_WRITE(1'b0),.FILE_ADW_READ(1'b0),.FILE_ADW_WRITE(1'b0),
        .FILE_MODE_READY(mode_ready),.FILE_OWNER_LIVE(owner_live),.FILE_GRANT_ACTIVE(grant_active),.FILE_ARMED(armed),.FILE_SERVICE_ACTIVE(file_active),.FILE_ECHO_SCOPE(echo_scope),
        .HID_KEY(16'h005a),.HID_MOUSE_PACKED(32'ha6880401),.HID_MOUSE_SEQUENCE(14'd3),.HID_MOUSE_VALID(1'b1),
        .AUDIO_PCM_ENABLE(audio_enable));
    localparam logic [3:0] HALT=1,BEGIN_LOAD=2,WRITE_WORD=3,CHECK_WORD=4,COMMIT=5,RUN=6,ABORT_LOAD=7;
    localparam logic [3:0] OK=0,STALE=1,BAD_ARGUMENT=2,BAD_PHASE=3,STORE_ERROR=4,HASH_ERROR=5;
    localparam logic [3:0] EMPTY=0,WRITING=1,VERIFYING=2,HASHED=3,COMMITTED=4,RUNNING=5,FAILED=6;

    integer checks=0,transactions=0,held_cycles=0,run_cycles=0,word_checks=0,lost,old_epoch;
    reg [1023:0] fixture_path;
    task tick;@(posedge clk);#1;endtask
    task ck(input logic yes,input string msg);
        if(yes!==1'b1)$fatal(1,"%s phase=%d epoch=%d seq=%d written=%d verified=%d code=%d",msg,phase,current_epoch,next_sequence,written_words,verified_words,rsp_code);else checks++;
    endtask
    task issue(input logic[3:0] op,input logic[31:0] epoch,seq,input logic[PAGE_COUNT_WIDTH-1:0] pages,
        input logic[ADDR_WIDTH-1:0] address,input logic[15:0] word_value,input logic[255:0] digest);
        begin
            @(negedge clk);ck(req_ready&&!rsp_valid,"one command at a time");
            req_opcode=op;req_epoch=epoch;req_sequence=seq;req_pages=pages;req_address=address;req_word=word_value;req_digest=digest;req_valid=1;tick;
            @(negedge clk);req_valid=0;
        end
    endtask
    task await_reply;
        integer n;
        begin n=0;while(!rsp_valid&&n<256)begin tick;n++;end
            ck(rsp_valid&&!req_ready,"bounded response, no second acceptance");end
    endtask
    task take_reply(input logic[3:0] code,input logic[31:0] epoch,seq,input logic[15:0] word_value,input integer stall);
        begin
            await_reply();ck(rsp_code==code&&rsp_epoch==epoch&&rsp_sequence==seq&&rsp_word==word_value,"typed response");
            repeat(stall)begin
                @(negedge clk);req_valid=1;req_opcode=HALT;req_epoch=epoch;req_sequence=next_sequence;tick;
                ck(rsp_valid&&!req_ready&&rsp_code==code&&rsp_epoch==epoch&&rsp_sequence==seq&&rsp_word==word_value,"stable response under stall");
            end
            @(negedge clk);req_valid=0;rsp_ready=1;tick;
            @(negedge clk);rsp_ready=0;ck(!rsp_valid,"reply consumed exactly once");
            transactions++;
        end
    endtask
    task command(input logic[3:0] op,input logic[PAGE_COUNT_WIDTH-1:0] pages,input logic[ADDR_WIDTH-1:0] address,input logic[15:0] word_value,
        input logic[255:0] digest,input logic[3:0] code,input logic[15:0] expected,input integer stall);
        logic[31:0] e,s;
        begin e=current_epoch;s=next_sequence;issue(op,e,s,pages,address,word_value,digest);
            take_reply(code,op==HALT&&code==OK?e+1:e,s,expected,stall);
            ck(next_sequence==(op==HALT&&code==OK?0:s+1),"monotonic sequence");end
    endtask
    task halt;
        begin command(HALT,0,0,0,0,OK,0,3);ck(host_hold&&cpu_blocked&&!image_ready&&!load_active&&phase==EMPTY,"new epoch revokes any old image");end
    endtask


    integer retires=0,wraps=0;
    always @(posedge clk)if(!dut.rst&&classic_mode)begin
        if(dut.cpu_retire)begin
            retires++;
            ck(!cpu_blocked&&verified_pin_match&&dut.cpu_instruction===fixture[dut.cpu_pc],"full core exact original retirement");
            ck(!dut.sel_vga&&!dut.sel_sprites&&!dut.sel_blitter&&!dut.sel_sound&&!dut.sel_irq&&!dut.sel_uart&&!dut.sel_rtc&&!dut.sel_timer&&!dut.sel_bank&&!dut.sel_mouse&&!dut.sel_mouse_meta&&!dut.sel_mailbox&&!dut.sel_pad&&!dut.sel_storage&&!dut.sel_bank_window&&!dut.overlay_selector_access,"all extension selects inert");
            ck(!mode_ready&&!owner_live&&!grant_active&&!armed&&!file_active&&!echo_scope&&!audio_enable&&!dut.irq_valid,"file, audio, IRQ isolated");
            if(dut.cpu_pc==15'h7fff)wraps++;
        end
    end
    initial begin
        if(!$value$plusargs("fixture=%s",fixture_path)||!$value$plusargs("digest=%h",trusted_digest))$fatal;
        $readmemh(fixture_path,fixture);
        repeat(15)tick;@(negedge clk);board_key[0]=1;rst=0;repeat(15)tick;
        ck(classic_mode&&cpu_blocked,"SW0=0 selects held Classic");
        @(negedge clk);legacy_addr=0;legacy_data=4;legacy_write=1;tick;
        @(negedge clk);legacy_write=0;tick;
        ck(!dut.hps_cpu_halt,"old mailbox cannot halt a protected Classic session");
        // Hostile native loader path must be disconnected in Classic.
        @(negedge clk);native_hold=1;native_cmd=1;tick;
        @(negedge clk);native_cmd=2;tick;
        @(negedge clk);native_cmd=0;native_hold=0;tick;
        ck(!load_active&&!image_ready&&cpu_blocked,"native loader cannot open Classic store");
        @(negedge clk);lease_valid=1;repeat(3)tick;halt;
        command(BEGIN_LOAD,1,0,0,trusted_digest,OK,0,0);
        for(integer j=0;j<32768;j++)command(WRITE_WORD,0,j,fixture[j],0,OK,0,0);
        for(integer j=0;j<32768;j++)command(CHECK_WORD,0,j,fixture[j],0,OK,fixture[j],0);
        ck(phase==HASHED&&verified_pin_match&&verified_digest==trusted_digest,"full core actual SHA");
        command(COMMIT,0,0,0,0,OK,0,0);
        ck(image_ready&&cpu_blocked,"full core commit held");
        command(RUN,0,0,0,0,OK,0,3);
        wait(wraps==1);#1;
        ck(dut.ram_inst.ram[32]===16'h0041&&dut.ram_inst.ram[33]===16'h0000&&dut.ram_inst.ram[34]===16'h0000,"Classic key only; native mouse/selector inert");
        ck(dut.ram_inst.framebuffer[0]===16'h0041,"Classic Screen write");
        @(negedge clk);sw=1;repeat(10)tick;
        ck(classic_mode,"SW0 change without reset must not change mode");
        @(negedge clk);key_valid=0;repeat(150)tick;
        ck(dut.ram_inst.ram[32]===16'h0000&&dut.ram_inst.framebuffer[0]===16'h0000,"Classic keyboard release neutral, no native fallback");
        @(negedge clk);lease_valid=0;#1;ck(cpu_blocked&&host_hold,"authority loss stops full core");
        repeat(3)tick;
        ck(!image_ready,"lease withdrawal invalidates image");
        @(negedge clk);board_key[0]=0;rst=1;repeat(8)tick;
        @(negedge clk);board_key[0]=1;rst=0;repeat(15)tick;
        ck(!classic_mode&&cpu_blocked&&!image_ready,"SW0=1 reset selects Hack+, no Classic image");
        // The inactive Classic wrapper holds and aborts its own conduit.
        // Native mode must ignore it and continue accepting ATO2 loader.
        @(negedge clk);native_hold=1;native_cmd=1;tick;
        ck(load_active&&cpu_blocked&&!image_ready,"native eight-page begin unaffected by Classic abort");
        @(negedge clk);native_cmd=2;tick;
        ck(written_words==1&&load_active,"native ordered write unaffected");
        @(negedge clk);native_cmd=16;tick;
        ck(!load_active&&!image_ready&&cpu_blocked,"native abort unaffected");
        $display("PASS full Atlas Classic source core %0d checks %0d commands %0d retires",checks,transactions,retires);$finish;
    end
    initial begin #25000000;$fatal(1,"full core watchdog");end
endmodule

// Actual extended top and ROM-loaded CPU, using the explicit absent-SDRAM
// responder. Pixel counters are forced only to accelerate frame boundaries.
`timescale 1ns/1ps
module tb_atlas_video_wide_top;
    reg clk=0; always #10 clk=~clk;
    reg pix=0; always #18.518 pix=~pix;
    reg locked=1;
    wire pix_out;
    reg [1:0] key=2'b10;
    reg [3:0] sw=0;
    reg [4:0] ha=0;
    reg [31:0] hd=0;
    reg hw=0;
    wire [31:0] hr;
    wire [23:0] rgb;
    wire de;
    atlas16_top #(.WIDE_720(1)) dut(.CLOCK_50(clk),.CLOCK_27(pix),.CLOCK_27_LOCKED(locked),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(pix_out),.HDMI_TX_DE(de),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(rgb),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),
        .SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),
        .HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    integer checks=0,requests=0,responses=0,backend=0;
    reg [25:0] last_addr=0;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1)
            $fatal(1,"%s PC=%h frame=%h",msg,dut.cpu_pc,dut.vga_frame_id); end
    endtask
    task tick; begin @(posedge clk); #1; end endtask
    task pt; begin @(posedge dut.clk_25mhz); #1; end endtask
    task host_write(input [4:0] a,input [31:0] d);
        begin @(negedge clk); ha=a; hd=d; hw=1; tick; @(negedge clk); hw=0; end
    endtask
    task load_word(input [14:0] a,input [15:0] w);
        begin host_write(2,a); host_write(3,w); host_write(0,2); repeat(2) tick; end
    endtask
    task reset_mode(input logic plus);
        begin @(negedge clk); key[0]=0; sw[0]=plus; repeat(4) pt;
            ck(!dut.video_mem_req_valid && !dut.video_mem_rsp_valid && !dut.vga_prefetch_busy &&
                !dut.vga_prefetch_error && !dut.vga_word_valid,"reset cancels all video paths");
            @(negedge clk); key[0]=1; repeat(8) tick;
            ck(dut.hack_plus==plus&&!dut.rst,"board mode selected");
        end
    endtask
    task boundary;
        reg [15:0] prev;
        begin @(negedge dut.clk_25mhz); prev=dut.vga_frame_id;
            force dut.vga_inst.h_cnt=10'd0; force dut.vga_inst.v_cnt=10'd480;
            pt; ck(dut.vga_frame_id===prev+16'd1,"actual renderer frame advance");
            release dut.vga_inst.h_cnt; release dut.vga_inst.v_cnt;
            force dut.vga_inst.h_cnt=10'd1; pt; release dut.vga_inst.h_cnt;
        end
    endtask
    task wait_error(input [25:0] expected,input integer count_before);
        integer i;
        begin i=0; while((responses==count_before || !dut.vga_prefetch_error) && i<160) begin tick; i=i+1; end
            ck(responses==count_before+1 && last_addr==expected && dut.vga_prefetch_error &&
               !dut.vga_prefetch_busy && !dut.vga_prefetch_fault,"one explicit failed video read");
            repeat(30) tick; ck(responses==count_before+1&&!dut.video_mem_req_valid,"failed frame not retried");
        end
    endtask
    always @(posedge clk) if(!dut.rst) begin
        if(!dut.hack_plus) ck(!dut.video_mem_req_valid&&!dut.video_mem_rsp_valid&&!dut.vga_word_valid,"classic video bus isolation");
        if(dut.video_mem_req_valid&&dut.video_mem_req_ready) begin
            requests<=requests+1; last_addr<=dut.video_mem_req_addr;
            ck(dut.hack_plus&&dut.video_mem_req_len==32,"video Q32 master only in Hack+");
        end
        if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready) begin
            responses<=responses+1;
            ck(dut.video_mem_rsp_error&&dut.video_mem_rsp_last&&dut.video_mem_rsp_data===0,"explicit terminal absent backend error");
        end
        if(dut.shared_req_valid&&dut.shared_req_ready) begin
            backend<=backend+1;
            ck(!dut.shared_req_write&&dut.shared_req_wdata===0&&dut.shared_req_len==32,"video Q32 read-only backend command");
        end
        ck(!dut.vga_word_valid&&!dut.memory_protocol_fault,"no fabricated pixel or malformed framing");
    end
    // Actual CPU program sets mode/base, commits, polls busy, writes RAM[32].
    task install(input logic invalid);
        begin
            load_word(17,16'hea87); load_word(16,16'h0010);
            load_word(15,16'hefc8); load_word(14,16'h0020); // success sentinel
            load_word(13,16'he301); load_word(12,16'h000a); // D;JGT poll
            load_word(11,16'hfc10); load_word(10,16'h6007); // D=M status
            load_word(9,16'hefc8); load_word(8,16'h6006); // commit
            load_word(7,16'he308); load_word(6,16'h6003); // M=D high base
            load_word(5,16'hec10); load_word(4,invalid?16'h03ff:16'h0001); // D=A
            // Low base = 1, high base = 1 (or illegal bit26).
            load_word(3,16'hefc8); load_word(2,16'h6002); // low base=1
            load_word(1,16'hefc8); load_word(0,16'h6001); // mode=1
            host_write(0,1);
        end
    endtask
    integer before_rsp,before_req;
    initial begin
        repeat(4) pt; reset_mode(0); ck(pix_out==pix,"external qualified 27 MHz selected"); install(0);
        repeat(40) tick; ck(requests==0&&responses==0&&backend==0,"classic no video traffic");
        reset_mode(1); wait_error(0,0); // default mono frame attempts base zero
        repeat(80) tick;
        ck(dut.vga_busy && dut.vga_mode && dut.vga_fb_base==27'h10001,"actual CPU writes and commits VGA registers");
        before_rsp=responses;
        boundary;
        wait_error(26'h10001,before_rsp);
        repeat(40) tick;
        ck(!dut.vga_busy&&!dut.vga_invalid&&dut.ram_inst.ram[32]===16'h1&&!dut.bank_fault,
           "CPU observes valid commit and continues despite video backend error");
        // Force representative image pixel, still no successful read.
        @(negedge dut.clk_25mhz); force dut.vga_inst.h_cnt=10'd0; force dut.vga_inst.v_cnt=10'd0;
        pt; ck(de&&rgb===0&&dut.vga_scanout_underflow,"missing image pixel black with underflow");
        release dut.vga_inst.h_cnt; release dut.vga_inst.v_cnt;
        before_req=requests; host_write(0,1); repeat(60) tick;
        ck(requests==before_req&&dut.vga_prefetch_error,"CPU reset preserves video fault of frame");
        // New board boot: install invalid configuration in Classic, then
        // verify invalid frame suppresses all SDRAM requests.
        reset_mode(0); install(1); before_rsp=responses;
        reset_mode(1); wait_error(0,before_rsp); repeat(80) tick;
        ck(dut.vga_busy,"invalid config queued");
        before_req=requests; boundary; repeat(60) tick;
        ck(dut.vga_invalid&&dut.vga_config_error&&dut.vga_prefetch_error&&
           requests==before_req&&!dut.vga_word_needed,"invalid frame rejects without memory traffic");
        // Shared reset cancels a genuine pending backend request.
        reset_mode(0); install(0);
        @(negedge clk); force dut.shared_req_ready=1'b0;
        reset_mode(1); wait(dut.shared_req_valid); #1;
        ck(dut.vga_prefetch_busy,"video request pending before shared reset");
        @(negedge clk); key[0]=0; sw[0]=0; repeat(4) pt;
        ck(!dut.shared_req_valid&&!dut.video_mem_req_valid&&!dut.video_mem_rsp_valid,"pending bus reset");
        release dut.shared_req_ready;
        @(negedge clk); key[0]=1; repeat(30) tick;
        ck(!dut.hack_plus&&!dut.vga_prefetch_busy&&!dut.vga_prefetch_error,"classic after cancel");
        @(negedge clk);locked=0;repeat(4) pt;ck(dut.rst&&!de,"loss of pixel lock resets both domains");
        @(negedge clk);locked=1;repeat(8) tick;ck(!dut.rst&&!dut.hack_plus,"lock reacquired in selected classic mode");
        $display("PASS atlas wide video top %0d checks %0d video requests %0d responses",checks,requests,responses);
        $finish;
    end
    initial begin #5000000; $fatal(1,"video top timeout"); end
endmodule

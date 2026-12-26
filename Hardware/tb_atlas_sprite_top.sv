// Actual Hack+ top with opt-in XSD PHY and HPS-loaded CPU program.
// Logical/PHY fixture only; no real FPGA pins or timing signoff.
`timescale 1ns/1ps
module tb_atlas_sprite_top;
    reg clk=0; always #10 clk=~clk;
    reg [1:0] key=2'b10;
    reg [3:0] sw=0;
    reg [4:0] ha=0;
    reg [31:0] hd=0;
    reg hw=0;
    wire [31:0] hr;
    wire [12:0] sa;
    tri [15:0] dq;
    wire [1:0] ba,dqm;
    wire cas_n,ras_n,we_n,cs_n,cke,sclk;
    wire [15:0] device_data;
    wire device_valid;
    wire [1:0] legacy_audio;
    wire [23:0] rgb_out;
    atlas16_top #(.USE_XSD_V25(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(rgb_out),
        .GPIO_0_AUDIO(legacy_audio),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(sa),.SDRAM_DQ(dq),.SDRAM_BA(ba),.SDRAM_CAS_N(cas_n),
        .SDRAM_RAS_N(ras_n),.SDRAM_WE_N(we_n),.SDRAM_CS_N(cs_n),
        .SDRAM_CKE(cke),.SDRAM_CLK(sclk),.SDRAM_DQM(dqm),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    assign #(5.4,5.4,5.4) dq=device_valid ? device_data : 16'hzzzz;
    xsd_command_model model(.clk(sclk),.rst(dut.ext_rst),.cmd({ras_n,cas_n,we_n}),.chip(cs_n),
        .addr(sa),.bank(ba),.dq_oe(dut.xsd_enabled.phy.oe_q),.dq_out(dq),.dq_sample(device_data),.dq_read_valid(device_valid));
    integer checks=0, sprite_req=0,sprite_rsp=0,i,p;
    reg [15:0] program_words[0:63];
    task ck(input logic yes,input string message);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s PC=%h h=%0d v=%0d",message,dut.cpu_pc,dut.vga_hcount,dut.vga_vcount);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task pt;begin @(posedge dut.clk_25mhz);#1;end endtask
    task host_write(input [4:0] a,input [31:0] d);
        begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end
    endtask
    task load_word(input [14:0] a,input [15:0] w);
        begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end
    endtask
    task board_reset(input logic plus);
        begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;
            @(negedge clk);key[0]=1;repeat(8)tick;ck(dut.hack_plus==plus&&!dut.rst,"mode");end
    endtask
    task wr(input [14:0] a,input [14:0] d);
        begin program_words[p]={1'b0,d};p=p+1;program_words[p]=16'hec10;p=p+1;
            program_words[p]={1'b0,a};p=p+1;program_words[p]=16'he308;p=p+1;end
    endtask
    always @(posedge clk) if(!dut.rst)begin
        if(!dut.hack_plus)ck(!dut.sprite_mem_req_valid&&!dut.sprite_valid_out,"Classic sprite isolation");
        if(dut.sprite_mem_req_valid&&dut.sprite_mem_req_ready)begin
            ck(dut.hack_plus&&dut.sprite_mem_req_len==16&&dut.sprite_mem_req_addr==26'h280000+sprite_req*16,"sprite master address/quantum");
            sprite_req=sprite_req+1;
        end
        if(dut.sprite_mem_rsp_valid&&dut.sprite_mem_rsp_ready)begin
            ck(!dut.sprite_mem_rsp_error&&dut.sprite_mem_rsp_last===((sprite_rsp%16)==15),"sprite master framing");
            sprite_rsp=sprite_rsp+1;
        end
        if(dut.hack_plus&&dut.sprite_sys_fault)$fatal(1,"sprite system fault");
    end
    integer end_loop;
    reg [15:0] tile_expected;
    function automatic [23:0] rgb(input [7:0] c);
        rgb={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    initial begin
        repeat(4)tick;board_reset(0);
        p=0;
        // Actual HPS-loaded Hack program: sprite 0 tile, X=Y=0, opaque,
        // framebuffer start 0x200000, color and atomic video commit.
        wr(15'h6100,0);wr(15'h6101,0);wr(15'h6102,0);wr(15'h6103,15'h28);
        wr(15'h6104,1);wr(15'h6105,0);
        wr(15'h6001,1);wr(15'h6002,0);wr(15'h6003,15'h20);wr(15'h6006,1);
        end_loop=p;program_words[p]=16'(p);p=p+1;program_words[p]=16'hea87;p=p+1;
        for(i=p-1;i>=0;i=i-1)load_word(15'(i),program_words[i]);host_write(0,1);
        repeat(100)tick;ck(sprite_req==0&&sprite_rsp==0,"Classic program has no sprite memory side effects");
        board_reset(1);
        wait(dut.vga_busy&&dut.cpu_pc==end_loop); wait(dut.config_mailbox.pending_valid);#1;
        ck(dut.spr_inst.regs[3]==16'h28&&dut.spr_inst.regs[4]==1,"actual CPU sprite MMIO writes");
        // Accelerate first frame boundary only. All tile handshakes and
        // first image scanout then run on the actual natural pixel clock.
        @(negedge dut.clk_25mhz);force dut.vga_inst.h_cnt=10'd0;force dut.vga_inst.v_cnt=10'd0;
        pt;release dut.vga_inst.h_cnt;release dut.vga_inst.v_cnt;
        force dut.vga_inst.h_cnt=10'd1;pt;release dut.vga_inst.h_cnt;
        ck(dut.vga_active_mode&&dut.vga_active_base==26'h200000,"actual color commit");
        wait(sprite_rsp==128);#1;ck(sprite_req==8&&dut.sprite_tile_errors==0,"all 128 tile words");
        // First visible texel, exact actual HDMI RGB and background validity.
        wait(dut.vga_hcount==64&&dut.vga_vcount==112);#1;
        tile_expected=model.word_value(26'h280000);
        ck(dut.sprite_valid_out&&dut.sprite_pixel_out===tile_expected[15:8]&&
            dut.sprite_frame_out==dut.vga_frame_id&&!dut.sprite_deadline_miss,"tagged sprite overlays first pixel");
        pt;ck(rgb_out===rgb(tile_expected[15:8])&&!dut.vga_scanout_underflow,"actual HDMI output with sprite");
        board_reset(0);repeat(20)tick;
        ck(!dut.sprite_valid_out&&!dut.sprite_mem_req_valid&&dut.sprite_tile_errors==0,"mode reset clears sprite cache");
        $display("PASS actual XSD sprite top %0d checks requests=%0d words=%0d",checks,sprite_req,sprite_rsp);$finish;
    end
    initial begin #10000000;$fatal(1,"sprite top timeout");end
endmodule

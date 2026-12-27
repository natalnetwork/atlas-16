// Real Atlas CPU/arbiter/DDR-client bridge/guard with independent native-line model.
// This behavioral test does not connect to physical HPS memory.
`timescale 1ns/1ps
module tb_atlas_ddr_top #(parameter integer PIXEL_PHASE=0,WIDE_720=0);
    reg clk=0;always #10 clk=~clk;
    reg pix27=0;always #18.518 pix27=~pix27;
    reg [1:0] key=2'b10;reg [3:0] sw=0;
    reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;wire [31:0] hr;
    wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
    wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
    reg port_rst=1,hps_ready=1,cfg_verified=1,enable_request=0,quiesce_request=0;
    reg [26:0] cfg_base_line=27'h0400000;wire enabled,quiescent,config_rejected,port_reset_active;
    wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
    reg [255:0] av_readdata=0;reg av_readdatavalid=0;
    integer cycle=0,checks=0,bank_accepts=0,blit_accepts=0,video_beats=0,native_reads=0,native_writes=0,i,j,slots=0,idx;
    reg stop_wait=0,waiting=0;integer delay_count=0;reg [255:0] pending;
    wire av_waitrequest=stop_wait||cycle%5==1;
    reg [25:0] tags[0:255];reg [15:0] values[0:255];
    function automatic [15:0] word_value(input [25:0] address);
        begin word_value=0;for(integer k=0;k<slots;k=k+1)if(tags[k]==address)word_value=values[k];end
    endfunction
    task store(input [25:0] a,input [15:0] data);
        integer slot;begin slot=-1;for(integer k=0;k<slots;k=k+1)if(tags[k]==a)slot=k;
        if(slot<0)begin slot=slots;slots=slots+1;if(slots>=256)$fatal(1,"sparse model exhausted");end
        tags[slot]=a;values[slot]=data;end
    endtask
    atlas_hps_ddr_guard guard(.*);
    atlas16_top #(.USE_HPS_DDR(1),.PIXEL_PHASE_SHIFT(PIXEL_PHASE),.WIDE_720(WIDE_720)) dut(.CLOCK_50(clk),.CLOCK_27(pix27),.CLOCK_27_LOCKED(1'b1),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
        .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
        .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
        .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
        .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
    task ck(input logic yes,input string message);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s PC=%h",message,dut.cpu_pc);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    always @(posedge dut.clk_25mhz)begin
        #1;if(!dut.rst)begin
            if(WIDE_720)ck(pix27&&dut.clk_25mhz==pix27,"actual external wide pixel clock");
            else ck(clk==!PIXEL_PHASE,"pixel clock phase corresponds to actual system edge");
        end
    end

    task host_write(input [4:0] a,input [31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input [14:0] a,input [15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
    task board_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;ck(dut.hack_plus==plus&&!dut.rst,"mode");end endtask
    always @(posedge clk)begin
        cycle<=cycle+1;av_readdatavalid<=0;
        if(port_rst)waiting<=0;
        else begin
            if(waiting)begin if(delay_count==0)begin av_readdatavalid<=1;av_readdata<=pending;waiting<=0;end else delay_count<=delay_count-1;end
            if((av_read||av_write)&&!av_waitrequest)begin
                ck(av_address>=27'h0400000&&av_address<27'h0800000,"no write/read outside synthetic aperture");
                ck(av_burstcount==1&&!waiting&&av_read!=av_write,"native single command ordering");
                if(av_read)begin native_reads<=native_reads+1;for(integer k=0;k<16;k=k+1)pending[k*16+:16]=word_value((av_address-27'h0400000)*16+k);waiting<=1;delay_count<=cycle%7;end
                else begin native_writes<=native_writes+1;ck($countones(av_byteenable)==2,"masked write");for(integer k=0;k<16;k=k+1)if(av_byteenable[k*2+:2]==3)store((av_address-27'h0400000)*16+k,av_writedata[k*16+:16]);end
            end
        end
        if(!dut.rst)begin
            ck(!dut.memory_protocol_fault,"bus framing");
            if(!dut.hack_plus)ck(!req_valid&&!dut.bank_mem_req_valid&&!dut.video_mem_req_valid,"Classic isolated");
            if(dut.bank_mem_req_valid&&dut.bank_mem_req_ready)bank_accepts=bank_accepts+1;
            if(dut.blit_mem_req_valid&&dut.blit_mem_req_ready)blit_accepts=blit_accepts+1;
            if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin ck(!dut.video_mem_rsp_error,"video response");video_beats=video_beats+1;end
        end
    end
    task install;
        begin
            load_word(69,16'hea87);
            load_word(68,16'h0044);
            load_word(67,16'he308);
            load_word(66,16'h0023);
            load_word(65,16'hfc10);
            load_word(64,16'h7100);
            load_word(63,16'he301);
            load_word(62,16'h003c);
            load_word(61,16'hfc10);
            load_word(60,16'h620a);
            load_word(59,16'he308);
            load_word(58,16'h6209);
            load_word(57,16'hec10);
            load_word(56,16'h0001);
            load_word(55,16'he308);
            load_word(54,16'h6208);
            load_word(53,16'hec10);
            load_word(52,16'h0001);
            load_word(51,16'he308);
            load_word(50,16'h6206);
            load_word(49,16'hec10);
            load_word(48,16'h00a5);
            load_word(47,16'he308);
            load_word(46,16'h6205);
            load_word(45,16'hec10);
            load_word(44,16'h0001);
            load_word(43,16'he308);
            load_word(42,16'h6204);
            load_word(41,16'hec10);
            load_word(40,16'h0002);
            load_word(39,16'he308);
            load_word(38,16'h6202);
            load_word(37,16'hec10);
            load_word(36,16'h0100);
            load_word(35,16'he308);
            load_word(34,16'h6430);
            load_word(33,16'hec10);
            load_word(32,16'h0000);
            load_word(31,16'he308);
            load_word(30,16'h0022);
            load_word(29,16'hfc10);
            load_word(28,16'h7000);
            load_word(27,16'he308);
            load_word(26,16'h6430);
            load_word(25,16'hec10);
            load_word(24,16'h2000);
            load_word(23,16'he308);
            load_word(22,16'h0021);
            load_word(21,16'hfc10);
            load_word(20,16'h7000);
            load_word(19,16'he308);
            load_word(18,16'h7000);
            load_word(17,16'hec10);
            load_word(16,16'h5678);
            load_word(15,16'he308);
            load_word(14,16'h6430);
            load_word(13,16'hec10);
            load_word(12,16'h0000);
            load_word(11,16'he308);
            load_word(10,16'h0020);
            load_word(9,16'hfc10);
            load_word(8,16'h7000);
            load_word(7,16'he308);
            load_word(6,16'h7000);
            load_word(5,16'hec10);
            load_word(4,16'h1234);
            load_word(3,16'he308);
            load_word(2,16'h6430);
            load_word(1,16'hec10);
            load_word(0,16'h2000);
            host_write(0,1);
        end
    endtask
    initial begin
        repeat(4)tick;@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;ck(enabled&&!config_rejected,"synthetic verified capability");
        board_reset(0);install;repeat(40)tick;
        ck(native_reads==0&&native_writes==0&&bank_accepts==0,"Classic independent");
        board_reset(1);i=0;while(dut.cpu_pc!=68&&i<20000)begin tick;i=i+1;end
        ck(i<20000&&!dut.bank_fault&&enabled,"Hack+ CPU completes using DDR3 backend");
        ck(dut.ram_inst.ram[32]===16'h1234&&dut.ram_inst.ram[33]===16'h5678&&dut.ram_inst.ram[34]===16'h1234,"CPU cross-bank read/write no aliases");
        ck(dut.ram_inst.ram[35]===16'ha5a5&&word_value(26'h100)===16'ha5a5&&!dut.blit_inst.failed,"CPU blitter fill through DDR3");
        ck(bank_accepts>=6&&blit_accepts>=1&&video_beats>0,"all three masters served");
        // Force a real old request into a held native command. Local FPGA
        // reset must not withdraw the command or disable the guard.
        host_write(0,1);@(negedge clk);stop_wait=1;
        i=0;while(!(av_read||av_write)&&i<1000)begin tick;i=i+1;end
        ck(i<1000,"native command active before KEY reset");
        @(negedge clk);key[0]=0;sw[0]=0;repeat(5)begin tick;ck((av_read||av_write)&&!client_drained&&enabled,"KEY reset cannot cancel native peer transaction");end
        @(negedge clk);stop_wait=0;key[0]=1;
        i=0;while(!client_drained&&i<1000)begin tick;i=i+1;end

        ck(i<1000&&enabled,"old transaction drained independently of client reset");
        repeat(8)tick;ck(!dut.hack_plus&&!dut.rst,"Classic committed after synchronized release");
        repeat(20)tick;ck(!req_valid&&!av_read&&!av_write,"Classic has no new native request");
        board_reset(1);i=0;while(dut.cpu_pc!=68&&i<20000)begin tick;i=i+1;end
        ck(i<20000&&!dut.bank_fault,"new Hack+ program receives no stale reply");
        $display("PASS actual Atlas+protected DDR path wide=%0d %0d checks bank=%0d blit=%0d video_beats=%0d native_reads=%0d native_writes=%0d",WIDE_720,checks,bank_accepts,blit_accepts,video_beats,native_reads,native_writes);$finish;
    end
    initial begin #2000000;$fatal(1,"DDR top timeout");end
endmodule

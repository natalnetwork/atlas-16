// HPS-loaded actual atlas16_top, real synchronous CPU+RAM, no board access.
`timescale 1ns/1ps
module tb_atlas_crc32_top #(parameter integer ENABLE_CRC=1,parameter integer PLUS=1,parameter integer IRQ=0);
    logic clk=0;always #10 clk=~clk;
    logic [1:0] key=2'b10;logic [3:0] sw=0;
    logic [4:0] ha=0;logic [31:0] hd=0;logic hw=0;wire [31:0] hr;
    atlas16_top #(.HPS_BOOT_HALT(1),.CRC_MMIO_CANDIDATE(ENABLE_CRC)) dut(
        .CLOCK_50(clk),.KEY(key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b1),.CLOCK_720P(1'b0),.CLOCK_720P_LOCKED(1'b1),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b1),.HPS_LW_RDATA(hr),
        .HPS_DDR_PORT_RST(1'b0),.HPS_DDR_REQ_READY(1'b0),.HPS_DDR_RSP_VALID(1'b0),
        .HPS_DDR_RSP_ERROR(1'b0),.HPS_DDR_RSP_LAST(1'b0),.HPS_DDR_RSP_DATA(16'b0),
        .HDMI_AUDIO_FAULT_EVENT(1'b0),.TEXT854_MMIO_RDATA(16'b0),.DISPLAY720_MMIO_RDATA(16'b0),
        .OVERLAY_HOST_HOLD(1'b0),.OVERLAY_LOAD_CMD(5'b0),.OVERLAY_LOAD_PAGES(3'b0),
        .OVERLAY_LOAD_ADDR(16'b0),.OVERLAY_LOAD_DATA(16'b0));
    localparam bit PRESENT=ENABLE_CRC&&PLUS;
    wire dbg_busy;
    wire [4:0] dbg_count;
    generate if(ENABLE_CRC)begin:dbg
        assign dbg_busy=dut.crc_candidate.device.busy;
        assign dbg_count=dut.crc_candidate.device.accepted;
    end else begin:dbg_absent
        assign dbg_busy=0;assign dbg_count=0;
    end endgenerate
    integer checks=0,clocks=0,retired=0,entries=0,returns=0,irq_in_crc=0;
    integer i,j,ncases,words,start_pc,software_pc,stop_pc,progfd,vectfd,rc;
    logic [15:0] rom[0:32767],vecs[0:31][0:18];
    logic [31:0] expected[0:31];
    logic [15:0] word_tmp;
    integer return_pc[0:31],current_case=0;
    integer begin_clock,begin_retired,writes=0,datawrites=0,capreads=0,statusreads=0,resultreads=0,fallback=0;
    logic in_crc=0,monitor=0,reset_probe=0,data_seen=0;
    reg[1023:0] romfile,vectorsfile;
    task ck(input logic cond,input string msg);
        begin checks=checks+1;if(cond!==1'b1)$fatal(1,"%s PC=%h A=%h D=%h",msg,dut.cpu_pc,dut.cpu_inst.reg_a,dut.cpu_inst.reg_d);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host(input logic[4:0] a,input logic[31:0] w);
        begin @(negedge clk);ha=a;hd=w;hw=1;tick;@(negedge clk);hw=0;end
    endtask
    task board(input logic plus);
        begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;
            @(negedge clk);key[0]=1;repeat(8)tick;
            ck(dut.hack_plus==plus&&!dut.rst&&dut.hps_cpu_halt,"latched board mode and loader hold");end
    endtask
    task load_word(input[14:0] a,input[15:0] w);
        begin host(2,a);host(3,w);host(0,2);repeat(2)tick;ck(dut.hps_cpu_halt&&dut.cpu_pc==0,"CPU held during HPS image load");end
    endtask
    task check_prefix;
        begin
            ck(dut.ram_inst.ram[16]==(PRESENT?16'hc319:0),"capability at real CPU");
            ck(dut.ram_inst.ram[17]==0&&dut.ram_inst.ram[23]==0&&dut.ram_inst.ram[24]==0,"reset/abort/partial status cleared");
            ck(dut.ram_inst.ram[18]==0&&dut.ram_inst.ram[19]==0,"neighbor apertures isolated");
            ck(dut.ram_inst.ram[20]==(PRESENT?1:0),"start status ready");
            ck(dut.ram_inst.ram[21]==(PRESENT?8:0),"RMW must fault, never push READY word");
            ck(dut.ram_inst.ram[22]==(PRESENT?8:0),"reserved offset write fault");
            ck(dut.ram_inst.ram[25]==(PLUS?16'h4001:0),"bank register read unchanged");
            ck(dut.ram_inst.ram[26]==16'h1234&&dut.ram_inst.framebuffer[0]==16'h1234,"classic screen path unchanged");
            ck(dut.ram_inst.ram[27]==0&&dut.ram_inst.ram[28]==0&&dut.ram_inst.ram[29]==0,"inactive/partial result zero");
        end
    endtask
    always @(posedge clk)begin
        clocks=clocks+1;
        if(!dut.rst&&dut.hps_cpu_halt)ck(!dut.cpu_retire&&!dut.cpu_mem_write,"held CPU no side effects");
        if(!dut.rst&&(!PRESENT||dut.cpu_rst_combined))
            ck(!dut.sel_crc_candidate&&!dut.crc_candidate_write,"Classic/disabled/reset aperture inert");
        if(dut.cpu_retire)begin
            retired=retired+1;
            if(reset_probe&&dut.cpu_mem_write&&dut.cpu_mem_addr==16'h6603)data_seen=1;
            if(monitor)begin
                if(dut.cpu_irq_accept)begin entries=entries+1;if(in_crc)irq_in_crc=irq_in_crc+1;end
                if(dut.cpu_irq_return_commit)returns=returns+1;
                if(dut.cpu_irq_context_valid)begin
                    if(dut.cpu_mem_write)ck(!(dut.cpu_mem_addr>=280&&dut.cpu_mem_addr<=299),"fixture ISR must not write scratch");
                    if(dut.cpu_mem_addr>=16'h6600&&dut.cpu_mem_addr<=16'h6607&&
                       (dut.cpu_read_intent||dut.cpu_mem_write))
                        ck(!dut.sel_crc_candidate&&!dut.crc_candidate_write&&dut.cpu_mem_in==0,"IRQ context cannot read/mutate arithmetic session");
                end
                if(dut.cpu_pc==start_pc)begin
                    ck(!in_crc&&current_case<ncases,"one CRC entry per input");
                    in_crc=1;begin_clock=clocks;begin_retired=retired;
                    writes=0;datawrites=0;capreads=0;statusreads=0;resultreads=0;fallback=0;
                end
                if(in_crc&&dut.cpu_pc==software_pc)fallback=fallback+1;
                if(in_crc&&!dut.cpu_irq_context_valid&&dut.cpu_mem_addr>=16'h6600&&dut.cpu_mem_addr<=16'h6607)begin
                    if(dut.cpu_mem_write)begin
                        ck(PRESENT&&dut.sel_crc_candidate&&dut.crc_candidate_write&&dut.per_write&&!dut.bank_owned&&!dut.overlay_selector_access&&
                           !dut.cpu_read_intent,"driver writes only through genuine retired MMIO, no RMW");
                        writes=writes+1;
                        if(dut.cpu_mem_addr==16'h6603)begin
                            ck(datawrites<19&&dut.cpu_mem_out==vecs[current_case][datawrites],"exact ordered immutable input word");
                            datawrites=datawrites+1;
                        end
                    end else if(dut.cpu_read_intent)begin
                        case(dut.cpu_mem_addr[2:0])
                            0:capreads=capreads+1;
                            2:statusreads=statusreads+1;
                            4,5:resultreads=resultreads+1;
                            default:$fatal(1,"unexpected CRC read");
                        endcase
                    end
                end
                if(in_crc&&dut.cpu_pc==return_pc[current_case])begin
                    ck(capreads==1,"one capability check");
                    ck(PRESENT?(writes==22&&datawrites==19&&resultreads==2&&statusreads>=21&&fallback==0):
                               (writes==0&&datawrites==0&&resultreads==0&&statusreads==0&&fallback==1),"exact enabled/fallback access path");
                    ck({dut.ram_inst.ram[281],dut.ram_inst.ram[282]}===expected[current_case],"exact returned CRC");
                    for(j=0;j<19;j=j+1)ck(dut.ram_inst.ram[450+j]===vecs[current_case][j],"immutable CRC input");
                    ck(dut.ram_inst.ram[279]==16'h5a5a&&dut.ram_inst.ram[300]==16'ha5a5,"scratch guards");
                    $display("RESULT %0d %0d %0d %0d %0d %0d",current_case,clocks-begin_clock,retired-begin_retired,writes,statusreads,fallback);
                    current_case=current_case+1;in_crc=0;
                end
            end
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("vectors=%s",vectorsfile)||
           !$value$plusargs("words=%d",words)||!$value$plusargs("start=%d",start_pc)||
           !$value$plusargs("software=%d",software_pc)||!$value$plusargs("stop=%d",stop_pc))$fatal;
        $readmemh(romfile,rom,0,words-1);vectfd=$fopen(vectorsfile,"r");
        rc=$fscanf(vectfd,"%d",ncases);ck(rc==1&&ncases>0&&ncases<=32,"vectors header");
        for(i=0;i<ncases;i=i+1)begin
            rc=$fscanf(vectfd,"%d %h",return_pc[i],expected[i]);ck(rc==2,"return expected");
            for(j=0;j<19;j=j+1)begin rc=$fscanf(vectfd,"%h",word_tmp);vecs[i][j]=word_tmp;ck(rc==1,"vector word");end
        end
        repeat(5)tick;board(PLUS);
        for(i=0;i<words;i=i+1)load_word(i,rom[i]);
        if(PRESENT)begin
            // Halt the real CPU while a partial session exists. No hierarchical
            // writes or force: the next boot verifies the initial status.
            reset_probe=1;host(5,1);host(0,6);
            for(i=0;i<1000&&!data_seen;i=i+1)tick;
            ck(data_seen&&dbg_busy&&dbg_count==1,"real DATA accepted with engine still busy");
            host(0,4);repeat(4)tick;ck(dut.cpu_rst_combined&&dut.hps_cpu_halt&&!dbg_busy&&dbg_count==0,"loader halt flushes device");
            // Second partial transaction, reset the board (without reloading
            // ROM) while busy. Existing reset-latched mode is maintained.
            data_seen=0;host(5,1);host(0,6);
            for(i=0;i<1000&&!data_seen;i=i+1)tick;
            ck(data_seen&&dbg_busy&&dbg_count==1,"second incomplete transaction");
            board(PLUS);ck(!dbg_busy&&dbg_count==0,"board reset flushes device");
            reset_probe=0;
        end
        host(5,IRQ?3:2);monitor=1;host(0,6);
        for(i=0;i<800000&&current_case<ncases;i=i+1)begin
            // DIP change without board reset must not change CPU mode.
            if(i==100)sw[0]=!PLUS;
            tick;
            if(i>100)ck(dut.hack_plus==PLUS,"DIP changes only with board reset");
        end
        ck(current_case==ncases&&!in_crc,"all tests returned");
        for(i=0;i<100&&dut.cpu_pc!=stop_pc;i=i+1)tick;
        ck(dut.cpu_pc==stop_pc&&dut.ram_inst.ram[30]==1,"guest completes");
        check_prefix();
        ck(dut.ram_inst.ram[32]==(PRESENT?16'hc319:0),"capability stable after traffic");
        ck(dut.ram_inst.ram[33]==0,"driver clears final status");
        ck(!IRQ||irq_in_crc>0,"real timer interrupts during CRC");
        ck(entries==returns&&!dut.cpu_irq_context_valid&&dut.ram_inst.ram[31]==entries,"exact IRQ context accounting");
        if(!IRQ)ck(entries==0,"no unexpected IRQ");
        else ck(dut.ram_inst.ram[34]==0,"ISR cannot observe arithmetic capability");
        $display("PASS real CRC top %0d checks %0d cases %0d IRQ entries/%0d returns; %0d during CRC",
                 checks,current_case,entries,returns,irq_in_crc);
        $finish;
    end
    initial begin #20000000;$fatal(1,"top timeout");end
endmodule

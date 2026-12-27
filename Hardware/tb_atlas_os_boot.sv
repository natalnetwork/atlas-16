// Physical-wrapper CPU/ROM/IRQ/banked framebuffer integration with synthetic DDR.
// Both modes use the identical assembled ROM via host loader. No physical RAM access.
`timescale 1ns/1ps
module tb_atlas_os_boot #(parameter integer ROM_WORDS=1,parameter integer SERVICES=0,parameter integer STORAGE=0,parameter integer FILESYSTEM=0,parameter integer DIRECTORY=0,parameter integer DIR_CASES=1,parameter integer LOOKUP=0,parameter integer FILE_READ=0,parameter integer CONSOLE=0,parameter integer SHELL=0,parameter integer SHELL_FS=0,parameter integer SHELL_DIR=0,parameter integer SHELL_RUN=0);
    reg clk=0;always #10 clk=~clk;
    reg [1:0] key=2'b10;reg [3:0] sw=0;
    reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;wire [31:0] hr;
    wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
    wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
    reg port_rst=1,hps_ready=1,cfg_verified=1,enable_request=0,quiesce_request=0;
    reg [26:0] cfg_base_line=27'h0400000;wire enabled,quiescent,config_rejected,port_reset_active;
    wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
    reg [255:0] av_readdata=0;reg av_readdatavalid=0;
    integer irq_accepts=0,irq_returns=0,guest_storage_writes=0;
    integer cycle=0,checks=0,bank_accepts=0,blit_accepts=0,video_beats=0,native_reads=0,native_writes=0,retired=0;
    reg stop_wait=0,waiting=0,inject_failure=0;integer delay_count=0;reg [255:0] pending;
    wire av_waitrequest=stop_wait||cycle%5==1;
    reg [15:0] words[0:8191],expected[0:8191],rom[0:ROM_WORDS-1];
    string rom_path,screen_path,fs_path;
    reg [15:0] fs_headers[0:3071];
    reg [15:0] dir_images[0:DIR_CASES*4353-1];
    string dir_path;
    reg [15:0] lookup_image[0:787];
    string lookup_path;
    reg [15:0] file_image[0:8216];
    string file_path;
    reg [15:0] console_font[0:767];
    string console_font_path;
    reg [15:0] shell_image[0:4095];
    string shell_image_path;
    reg [15:0] shell_dir_image[0:767];
    string shell_dir_path;
    reg [15:0] shell_run_image[0:1791];
    string shell_run_path;
    function automatic [15:0] word_value(input [25:0] address);
        word_value=address<8192 ? words[address] : 16'h0000;
    endfunction
    task store(input [25:0] a,input [15:0] data);
        begin
            if(a>=8192)$fatal(1,"guest wrote outside reserved framebuffer");
            if(!(inject_failure&&a==0))words[a]=data;
        end
    endtask
    atlas_hps_ddr_guard guard(.*);
    atlas16_top #(.USE_HPS_DDR(1),.PIXEL_PHASE_SHIFT(1),.HPS_BOOT_HALT(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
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
    task host_write(input [4:0] a,input [31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input [14:0] a,input [15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
    task board_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;ck(dut.hack_plus==plus&&!dut.rst,"mode");end endtask
    always @(posedge clk)begin
        cycle<=cycle+1;av_readdatavalid<=0;
        if(port_rst)waiting<=0;
        else begin
            if(waiting)begin if(delay_count==0)begin av_readdatavalid<=1;av_readdata<=pending;waiting<=0;end else delay_count<=delay_count-1;end
            if((av_read||av_write)&&!av_waitrequest)begin
                ck(av_address>=27'h0400000&&av_address<27'h0800000,"no read/write outside synthetic aperture");
                ck(av_burstcount==1&&!waiting&&av_read!=av_write,"native single command ordering");
                if(av_read)begin native_reads<=native_reads+1;for(integer k=0;k<16;k=k+1)pending[k*16+:16]=word_value((av_address-27'h0400000)*16+k);waiting<=1;delay_count<=cycle%7;end
                else begin native_writes<=native_writes+1;ck($countones(av_byteenable)==2,"masked write");for(integer k=0;k<16;k=k+1)if(av_byteenable[k*2+:2]==3)store((av_address-27'h0400000)*16+k,av_writedata[k*16+:16]);end
            end
        end
        if(!dut.rst)begin
            if(dut.cpu_retire)retired=retired+1;
            if(dut.per_write&&dut.sel_storage)begin
                guest_storage_writes=guest_storage_writes+1;
                if(dut.cpu_mem_addr==16'h6480&&(dut.cpu_mem_out==1||dut.cpu_mem_out==3))$fatal(1,"read-only sector HAL issued a write command");
                if(dut.cpu_mem_addr==16'h6485)$fatal(1,"read-only sector HAL wrote DATA");
            end
            if(dut.cpu_irq_accept)irq_accepts=irq_accepts+1;
            if(dut.cpu_irq_return_commit)irq_returns=irq_returns+1;
            if(dut.memory_protocol_fault)$fatal(1,"bus framing");
            if(!dut.hack_plus&&(req_valid||dut.bank_mem_req_valid||dut.video_mem_req_valid))$fatal(1,"Classic isolation");
            if(dut.bank_mem_req_valid&&dut.bank_mem_req_ready)bank_accepts=bank_accepts+1;
            if(dut.blit_mem_req_valid&&dut.blit_mem_req_ready)blit_accepts=blit_accepts+1;
            if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin if(dut.video_mem_rsp_error)$fatal(1,"video response");video_beats=video_beats+1;end
        end
    end
    task keyboard(input [15:0] value,input [15:0] count,input [15:0] last);
        begin
            host_write(5,{16'b0,value});repeat(250)tick;
            ck(dut.ram_inst.ram[23]==value&&dut.ram_inst.ram[24]==count&&dut.ram_inst.ram[25]==last,"key state/press count/last key");
        end
    endtask
    task service_test(input logic plus);
        integer limit,old_accepts,old_returns;
        begin
            limit=0;
            while(dut.ram_inst.ram[20]==0&&limit<1000)begin tick;limit=limit+1;end
            ck(dut.ram_inst.ram[20]==(plus?2:1),"guest services initialized");
            ck(dut.ram_inst.ram[21]==0&&dut.ram_inst.ram[22]==0,"initial service ticks");
            ck(plus?(dut.irq_ctrl.enable&&dut.irq_ctrl.mask==4&&dut.irq_ctrl.vectors[2]!=0):(!dut.irq_ctrl.enable&&dut.irq_ctrl.mask==0),"timer IRQ only in Plus");
            keyboard(65,1,65);keyboard(65,1,65);keyboard(0,1,65);
            keyboard(65,2,65);keyboard(66,3,66);keyboard(0,3,66);
            old_accepts=irq_accepts;old_returns=irq_returns;
            if(plus)begin
                // Set low word near rollover only as a test precondition.
                @(negedge clk);dut.ram_inst.ram[21]=16'hffff;
                limit=0;
                while(dut.ram_inst.ram[22]==0&&limit<100000)begin tick;limit=limit+1;end
                ck(limit<100000&&dut.ram_inst.ram[21]==0&&dut.ram_inst.ram[22]==1,"actual timer ISR carry");
                limit=0;
                while(dut.ram_inst.ram[21]==0&&limit<100000)begin tick;limit=limit+1;end
                repeat(100)tick;
                ck(limit<100000&&dut.ram_inst.ram[21]==1&&dut.ram_inst.ram[22]==1,"second actual timer ISR");
                ck(irq_accepts-old_accepts==2&&irq_returns-old_returns==2&&!dut.irq_in_service,"precise entry and return");
                keyboard(67,4,67);
            end else begin
                repeat(1000)tick;
                ck(irq_accepts==old_accepts&&irq_returns==old_returns&&dut.ram_inst.ram[21]==0,"Classic no interrupt services");
            end
        end
    endtask
    task submit_sector(input [15:0] lo,input [15:0] hi,input [15:0] timeout_ticks,input [15:0] cmd);
        begin
            @(negedge clk);dut.ram_inst.ram[28]=lo;dut.ram_inst.ram[29]=hi;dut.ram_inst.ram[30]=timeout_ticks;dut.ram_inst.ram[27]=cmd;
            repeat(250)tick;
            ck(dut.ram_inst.ram[27]==0,"sector request consumed");
        end
    endtask
    task sector_status(input [15:0] expected_status,input integer max_cycles);
        integer i;
        begin
            i=0;while(dut.ram_inst.ram[31]!==expected_status&&i<max_cycles)begin tick;i=i+1;end
            ck(dut.ram_inst.ram[31]===expected_status,"sector completion status");
        end
    endtask
    task claim_sector(input [31:0] lba,input [31:0] id);
        integer i;
        begin
            @(negedge clk);ha=16;#1;
            for(i=0;i<2000&&!(hr&1);i=i+1)tick;
            ck((hr&7)==5,"HPS sees read request, not write");
            @(negedge clk);ha=17;#1;ck(hr==32'h12345678,"request session");
            @(negedge clk);ha=18;#1;ck(hr==id,"request ID");
            @(negedge clk);ha=19;#1;ck(hr==lba,"32-bit LBA");
            host_write(21,id);host_write(22,1);
        end
    endtask
    task storage_test(input logic plus);
        integer old_writes,old_irq,i;
        begin
            old_writes=guest_storage_writes;
            @(negedge clk);
            for(i=0;i<256;i=i+1)dut.ram_inst.ram[3840+i]=16'hdead;
            dut.ram_inst.ram[3839]=16'hcafe;dut.ram_inst.ram[4096]=16'h4321;
            submit_sector(16'hcdef,16'h89ab,20,1);
            sector_status(3,1000);ck(guest_storage_writes==old_writes,"unavailable sector makes no hardware writes");
            if(plus)begin
                host_write(20,32'h12345678);host_write(22,0);
                submit_sector(16'hcdef,16'h89ab,20,1);
                sector_status(1,1000);claim_sector(32'h89abcdef,1);old_irq=irq_returns;
                // Keyboard remains serviced while the read request is outstanding.
                keyboard(68,5,68);
                if(FILESYSTEM)begin
                    submit_mount(1);mount_status(6);header_metadata_zero();
                    ck(dut.ram_inst.ram[31]==1,"busy filesystem probe does not interrupt owned sector");
                end
                submit_sector(16'hffff,16'hffff,1,1);
                ck(dut.ram_inst.ram[42]==1&&dut.ram_inst.ram[31]==1,"overlap dropped without aborting owned request");
                @(negedge clk);ha=19;#1;ck(hr==32'h89abcdef,"in-flight LBA immutable");
                for(i=0;i<256;i=i+1)begin host_write(23,i);host_write(24,16'ha500^i);end
                host_write(22,2);
                sector_status(2,200000);
                for(i=0;i<256;i=i+1)ck(dut.ram_inst.ram[3840+i]===(16'ha500^i),"all 256 indexed words");
                ck(dut.ram_inst.ram[3839]===16'hcafe&&dut.ram_inst.ram[4096]===16'h4321,"sector buffer bounds");
                ck(dut.ram_inst.ram[32]==0,"success error cleared");
                @(negedge clk);ha=16;#1;ck(hr==32'h20,"success ACK releases transport");
                // Host error is terminal and does not publish valid contents.
                submit_sector(1,0,20,1);claim_sector(1,2);host_write(22,32'h00005a03);
                sector_status(5,10000);ck(dut.ram_inst.ram[32]===16'h5a03,"host error retained before ACK");
                @(negedge clk);ha=16;#1;ck(hr==32'h20,"error ACK releases transport");
                // Timeout on a claimed READ cancels it, then stale host completion cannot win.
                submit_sector(2,0,2,1);claim_sector(2,3);
                sector_status(6,200000);ck(dut.ram_inst.ram[32]===16'h0005,"timeout cancel captured");
                host_write(22,2);@(negedge clk);ha=16;#1;ck(hr==32'h20,"stale completion cannot republish");
                ck(irq_returns>old_irq,"timer continues during storage work");
                // A new request works after cancellation; incomplete host success rejected.
                submit_sector(3,0,20,1);claim_sector(3,4);
                host_write(23,0);host_write(24,16'h1234);host_write(22,2);
                sector_status(5,10000);ck(dut.ram_inst.ram[32]===16'h0004,"partial transfer error");
                // Cancel a queued unclaimed request, then exercise a complete
                // second read (including data changed from the first one).
                submit_sector(4,0,2,1);sector_status(6,200000);
                ck(dut.ram_inst.ram[32]===16'h0005,"unclaimed timeout cancels");
                submit_sector(5,0,20,1);claim_sector(5,6);
                for(i=0;i<256;i=i+1)begin host_write(23,i);host_write(24,16'h5a00^i);end
                host_write(22,2);sector_status(2,200000);
                for(i=0;i<256;i=i+1)ck(dut.ram_inst.ram[3840+i]===(16'h5a00^i),"fresh full read after cancel");
                submit_sector(0,0,16'h8000,1);sector_status(8,1000);
                submit_sector(0,0,20,3);sector_status(8,1000);
                @(negedge clk);ha=16;#1;ck(hr==32'h20,"invalid requests never start I/O");
            end else begin
                ck(guest_storage_writes==old_writes,"Classic sector HAL isolated");
                for(i=0;i<256;i=i+1)ck(dut.ram_inst.ram[3840+i]===16'hdead,"Classic buffer untouched");
            end
        end
    endtask
    task submit_mount(input [15:0] cmd);
        begin
            @(negedge clk);dut.ram_inst.ram[43]=cmd;repeat(500)tick;
            ck(dut.ram_inst.ram[43]==0,"filesystem request consumed");
        end
    endtask
    task mount_status(input [15:0] expected_status);
        integer i;
        begin
            i=0;while(dut.ram_inst.ram[44]!==expected_status&&i<200000)begin tick;i=i+1;end
            ck(dut.ram_inst.ram[44]===expected_status,$sformatf("filesystem status expected=%0d actual=%0d sector=%0d rawerror=%h",expected_status,dut.ram_inst.ram[44],dut.ram_inst.ram[31],dut.ram_inst.ram[32]));
        end
    endtask
    task header_metadata_zero;
        begin
            for(integer k=45;k<=49;k=k+1)ck(dut.ram_inst.ram[k]===0,"invalid header never publishes metadata");
        end
    endtask
    task filesystem_test(input logic plus);
        integer old_writes,old_irq,idx,k;
        begin
            old_writes=guest_storage_writes;old_irq=irq_returns;
            submit_mount(1);
            if(!plus)begin
                mount_status(3);header_metadata_zero();
                ck(guest_storage_writes==old_writes,"Classic filesystem isolated");
            end else begin
                // Sector HAL has completed request ID 6 before this task.
                for(idx=0;idx<12;idx=idx+1)begin
                    if(idx!=0)submit_mount(1);
                    mount_status(1);claim_sector(0,7+idx);
                    if(idx==0)keyboard(69,6,69);
                    for(k=0;k<256;k=k+1)begin host_write(23,k);host_write(24,fs_headers[idx*256+k]);end
                    host_write(22,2);
                    if(idx==0||idx==10||idx==11)begin
                        mount_status(2);
                        ck(dut.ram_inst.ram[45]===fs_headers[idx*256+4]&&dut.ram_inst.ram[46]===fs_headers[idx*256+6]&&
                           dut.ram_inst.ram[47]===fs_headers[idx*256+7]&&dut.ram_inst.ram[48]===fs_headers[idx*256+8]&&
                           dut.ram_inst.ram[49]===fs_headers[idx*256+9],"verified header metadata");
                    end else begin mount_status(4);header_metadata_zero();end
                    @(negedge clk);ha=16;#1;ck(hr==32'h20,"filesystem header read released");
                end
                submit_mount(1);claim_sector(0,19);host_write(22,32'h00005a03);
                mount_status(3);header_metadata_zero();
                ck(dut.ram_inst.ram[32]===16'h5a03,"filesystem propagates sector error");
                ck(irq_returns>old_irq,"timer continues during header checks");
            end
            submit_mount(2);mount_status(5);header_metadata_zero();
        end
    endtask
    task directory_test(input logic plus);
        integer id,idx,base,dirs,lba,k,limit,old_writes,old_irq;
        reg [15:0] expected_status;
        begin
            old_writes=guest_storage_writes;old_irq=irq_returns;
            submit_mount(2);mount_status(5);header_metadata_zero();
            if(!plus)begin
                submit_mount(1);mount_status(3);header_metadata_zero();
                ck(guest_storage_writes==old_writes,"Classic directory isolated");
            end else begin
                id=7;
                for(idx=0;idx<DIR_CASES;idx=idx+1)begin
                    base=idx*4353+1;expected_status=dir_images[base-1];dirs=dir_images[base+6];
                    submit_mount(1);mount_status(1);claim_sector(0,id);id=id+1;
                    if(idx==0)begin
                        submit_mount(2);mount_status(1);
                        ck(dut.ram_inst.ram[31]==1,"overlap cannot abandon active header");
                    end
                    for(k=0;k<256;k=k+1)begin host_write(23,k);host_write(24,dir_images[base+k]);end
                    host_write(22,2);mount_status(2);
                    submit_mount(2);mount_status(7);
                    lba=1;
                    // Supply only declared directory LBAs, no data extents.
                    while(lba<=dirs&&dut.ram_inst.ram[44]==7)begin
                        @(negedge clk);ha=16;#1;limit=0;
                        while(!(hr&1)&&dut.ram_inst.ram[44]==7&&limit<200000)begin tick;limit=limit+1;end
                        ck(limit<200000,"bounded directory sector progress");
                        if(dut.ram_inst.ram[44]==7)begin
                            claim_sector(lba,id);id=id+1;
                            if(idx==0&&lba==1)begin
                                submit_mount(1);mount_status(7);
                                ck(dut.ram_inst.ram[31]==1,"overlap cannot abandon active directory");
                            end
                            if(expected_status==3)host_write(22,32'h00005a03);
                            else begin
                                for(k=0;k<256;k=k+1)begin host_write(23,k);host_write(24,dir_images[base+256*lba+k]);end
                                host_write(22,2);
                            end
                            lba=lba+1;
                            // Allow parse/next request or terminal state.
                            repeat(200)tick;
                        end
                    end
                    mount_status(expected_status);
                    if(expected_status==8)begin
                        ck(lba==dirs+1,"all declared directory sectors consumed");
                        ck(dut.ram_inst.ram[45]===dir_images[base+4]&&dut.ram_inst.ram[47]===dir_images[base+7],"validated metadata retained");
                    end else header_metadata_zero();
                    @(negedge clk);ha=16;#1;ck(hr==32'h20,"directory releases transport, no data request");
                    $display("directory fixture=%0d result=%0d",idx,expected_status);$fflush();
                end
                ck(irq_returns>old_irq,"timer continues during directory validation");
            end
        end
    endtask
    task set_query(input string name);
        integer i;
        reg [15:0] packed_word;
        begin
            @(negedge clk);dut.ram_inst.ram[93]=name.len();
            for(i=0;i<8;i=i+1)begin
                packed_word=0;
                if(i*2<name.len())packed_word[7:0]=name[i*2];
                if(i*2+1<name.len())packed_word[15:8]=name[i*2+1];
                dut.ram_inst.ram[94+i]=packed_word;
            end
        end
    endtask
    task lookup_feed(input integer cmd,input integer expected_status,input integer expected_entry,input logic mutate_query,input logic corrupt_tail,inout integer id);
        integer lba,k,limit;
        reg [15:0] data;
        begin
            submit_mount(cmd);mount_status(7);
            for(lba=1;lba<=2;lba=lba+1)begin
                @(negedge clk);ha=16;#1;limit=0;
                while(!(hr&1)&&dut.ram_inst.ram[44]==7&&limit<200000)begin tick;limit=limit+1;end
                ck(limit<200000&&dut.ram_inst.ram[44]==7,"bounded lookup sector progress");
                if(lba==2)for(k=110;k<=114;k=k+1)ck(dut.ram_inst.ram[k]===0,"candidate stays private across sectors");
                claim_sector(lba,id);id=id+1;
                if(lba==1&&mutate_query)set_query("Z-LAST");
                for(k=0;k<256;k=k+1)begin
                    data=lookup_image[lba*256+k];
                    if(corrupt_tail&&lba==2&&k==15)data=data^1;
                    host_write(23,k);host_write(24,data);
                end
                host_write(22,2);
                // No candidate may be published after the first sector.
                if(lba==1)begin
                    for(k=110;k<=114;k=k+1)ck(dut.ram_inst.ram[k]===0,"candidate remains private");
                end
            end
            mount_status(expected_status);
            if(expected_status==9)begin
                for(k=0;k<5;k=k+1)ck(dut.ram_inst.ram[110+k]===lookup_image[768+expected_entry*5+k],"verified lookup extent");
            end else for(k=110;k<=114;k=k+1)ck(dut.ram_inst.ram[k]===0,"no extent published on miss/error");
            @(negedge clk);ha=16;#1;ck(hr==32'h20,"lookup read released");
        end
    endtask
    task lookup_test(input logic plus);
        integer id,k,old_irq,old_writes;
        begin
            old_writes=guest_storage_writes;old_irq=irq_returns;
            set_query("A");submit_mount(3);mount_status(5);
            if(!plus)begin
                ck(guest_storage_writes==old_writes,"Classic lookup isolated");
            end else begin
                id=7;
                submit_mount(1);claim_sector(0,id);id=id+1;
                for(k=0;k<256;k=k+1)begin host_write(23,k);host_write(24,lookup_image[k]);end
                host_write(22,2);mount_status(2);
                lookup_feed(2,8,0,0,0,id);
                set_query("A");lookup_feed(3,9,0,1,0,id); // query snapshot preserved
                set_query("AZ");lookup_feed(3,9,1,0,0,id);
                set_query("EMPTY");lookup_feed(3,9,2,0,0,id);
                set_query("Z-LAST");lookup_feed(3,9,3,0,0,id);
                set_query("NOPE");lookup_feed(3,10,0,0,0,id);
                set_query("a");lookup_feed(3,10,0,0,0,id);
                set_query("A");lookup_feed(3,4,0,0,1,id);header_metadata_zero();
                ck(irq_returns>old_irq,"timer continues during lookup scans");
            end
        end
    endtask
    task file_host_sector(input integer lba,input integer id,input integer damage);
        integer k;
        reg [15:0] data;
        begin
            claim_sector(lba,id);
            if(damage==3)host_write(22,32'h00005a03);
            else begin
                for(k=0;k<256;k=k+1)begin
                    data=file_image[256*lba+k];
                    if(damage==1&&k==1)data=data^16'h0100; // odd high-byte padding
                    if(damage==2&&k==0)data=data^16'h0001; // payload checksum
                    host_write(23,k);host_write(24,data);
                end
                host_write(22,2);
            end
        end
    endtask
    task file_mount(inout integer id);
        begin
            $display("file fixture: mount id=%0d",id);$fflush();
            submit_mount(1);mount_status(1);file_host_sector(0,id,0);id=id+1;mount_status(2);
            submit_mount(2);mount_status(7);file_host_sector(1,id,0);id=id+1;mount_status(8);
        end
    endtask
    task file_lookup(input string name,input integer entry,inout integer id);
        integer k;
        begin
            $display("file fixture: lookup %s id=%0d",name,id);$fflush();
            set_query(name);submit_mount(3);mount_status(7);file_host_sector(1,id,0);id=id+1;mount_status(9);
            ck(dut.ram_inst.ram[131]===0,"new lookup invalidates prior file length");
            for(k=0;k<5;k=k+1)ck(dut.ram_inst.ram[110+k]===file_image[8192+entry*5+k],"validated file lookup metadata");
        end
    endtask
    task file_read(input integer entry,input integer expected_status,input integer damage,inout integer id);
        integer lba,count,size,k,i,limit,old_writes,mutate;
        begin
            lba=file_image[8192+entry*5];count=file_image[8192+entry*5+1];size=file_image[8192+entry*5+2];
            old_writes=guest_storage_writes;
            $display("file fixture: entry=%0d expected=%0d damage=%0d id=%0d",entry,expected_status,damage,id);$fflush();
            submit_mount(4);
            if(count==0||expected_status==13)begin
                mount_status(expected_status);ck(old_writes==guest_storage_writes,"empty or too-large file makes no READ");
            end else begin
                mount_status(11);
                for(i=0;i<count&&dut.ram_inst.ram[44]==11;i=i+1)begin
                    @(negedge clk);ha=16;#1;limit=0;
                    while(!(hr&1)&&dut.ram_inst.ram[44]==11&&limit<200000)begin tick;limit=limit+1;end
                    ck(limit<200000&&dut.ram_inst.ram[44]==11,"bounded file sector progress");
                    ck(dut.ram_inst.ram[131]===0,"length remains private until complete");
                    mutate=0;if(i==count-1)mutate=damage;
                    // Overlapping command cannot cancel the owned file read.
                    if(i==0&&entry==0&&damage==0)begin
                        claim_sector(lba+i,id);id=id+1;
                        submit_mount(1);mount_status(11);ck(dut.ram_inst.ram[31]==1,"overlap preserves file read");
                        for(k=0;k<256;k=k+1)begin host_write(23,k);host_write(24,file_image[256*(lba+i)+k]);end
                        host_write(22,2);
                    end else begin file_host_sector(lba+i,id,mutate);id=id+1;end
                    repeat(200)tick;
                end
                mount_status(expected_status);
            end
            if(expected_status==12)begin
                ck(dut.ram_inst.ram[131]==size,"validated file length");
                for(k=0;k<count*256;k=k+1)ck(dut.ram_inst.ram[4096+k]===file_image[lba*256+k],"complete staged bytes/padding");
            end else ck(dut.ram_inst.ram[131]===0,"file contents unpublished on rejection/error");
            ck(dut.ram_inst.ram[6144]===16'hbeef,"staging bounds");
            @(negedge clk);ha=16;#1;ck(hr==32'h20,"file READ releases transport");
        end
    endtask
    task file_test(input logic plus);
        integer id,old_writes,old_irq;
        begin
            old_writes=guest_storage_writes;old_irq=irq_returns;
            @(negedge clk);dut.ram_inst.ram[6144]=16'hbeef;
            submit_mount(4);mount_status(5);
            if(!plus)ck(guest_storage_writes==old_writes,"Classic file read isolated");
            else begin
                id=7;file_mount(id);
                file_lookup("A",0,id);file_read(0,12,0,id);
                file_lookup("B",1,id);file_read(1,12,0,id);
                file_lookup("EMPTY",2,id);file_read(2,12,0,id);
                file_lookup("LARGE",3,id);file_read(3,13,0,id);
                file_lookup("MAX",4,id);file_read(4,12,0,id);
                file_lookup("A",0,id);file_read(0,4,1,id);header_metadata_zero();
                file_mount(id);file_lookup("B",1,id);file_read(1,4,2,id);header_metadata_zero();
                file_mount(id);file_lookup("B",1,id);file_read(1,3,3,id);header_metadata_zero();
                ck(dut.ram_inst.ram[32]===16'h5a03,"file READ propagates host error");
                ck(irq_returns>old_irq,"timer continues during file reads");
            end
        end
    endtask
    function automatic [15:0] screen_word(input logic plus,input integer offset);
        screen_word=plus?words[offset]:dut.ram_inst.framebuffer[offset];
    endfunction
    task console_cell(input logic plus,input integer row,input integer col,input integer code);
        integer yy,offset;
        begin
            for(yy=0;yy<8;yy=yy+1)begin
                offset=(32+row*8+yy)*32+col;
                ck(screen_word(plus,offset)===console_font[(code-32)*8+yy],$sformatf("console glyph row=%0d col=%0d char=%0d scan=%0d actual=%h expected=%h",row,col,code,yy,screen_word(plus,offset),console_font[(code-32)*8+yy]));
            end
        end
    endtask
    task console_ready(input logic plus);
        integer limit,i;
        string prompt;
        begin
            limit=0;
            while(dut.ram_inst.ram[142]!==2&&limit<50000)begin tick;limit=limit+1;end
            ck(dut.ram_inst.ram[142]===2,"guest console initialized");
            prompt="ATLAS> ";
            ck(dut.ram_inst.ram[143]==prompt.len()&&dut.ram_inst.ram[144]==0,"initial prompt cursor");
            for(i=0;i<768;i=i+1)ck(dut.ram_inst.ram[6144+i]===console_font[i],"font loaded into reserved RAM");
            for(i=0;i<prompt.len();i=i+1)console_cell(plus,0,i,prompt[i]);
        end
    endtask
    task console_put(input logic[15:0] code,input logic[15:0] status);
        integer limit;
        begin
            @(negedge clk);dut.ram_inst.ram[145]=code;dut.ram_inst.ram[146]=1;
            limit=0;
            while((dut.ram_inst.ram[146]!=0||dut.ram_inst.ram[147]===1)&&limit<800000)begin tick;limit=limit+1;end
            ck(limit<800000&&dut.ram_inst.ram[147]===status,"console put status");
            ck(dut.bank_window.bank_index==0&&!dut.bank_window.write_protect,"console restores bank0");
        end
    endtask
    task console_cursor(input integer row,input integer col);
        begin @(negedge clk);dut.ram_inst.ram[144]=row;dut.ram_inst.ram[143]=col;end
    endtask
    task console_test(input logic plus);
        integer i,old_irq;
        begin
            old_irq=irq_returns;
            @(negedge clk);dut.ram_inst.ram[6912]=16'hcafe;
            console_put(65,2);console_cell(plus,0,7,65);
            console_put(97,2);console_cell(plus,0,8,97);
            ck(dut.ram_inst.ram[143]==9,"lowercase advances");
            console_put(8,2);console_cell(plus,0,8,32);
            ck(dut.ram_inst.ram[143]==8,"backspace erases previous cell");
            console_put(13,2);ck(dut.ram_inst.ram[143]==0,"carriage return");
            console_put(90,2);console_cell(plus,0,0,90);console_cell(plus,0,1,84);
            console_put(10,2);ck(dut.ram_inst.ram[144]==1&&dut.ram_inst.ram[143]==0,"newline cursor");
            console_put(16'hffff,2);console_cell(plus,1,0,127);
            console_cursor(11,31);console_put(88,2);console_cell(plus,11,31,88);
            ck(dut.ram_inst.ram[144]==12&&dut.ram_inst.ram[143]==0,"wrap across bank boundary");
            console_put(89,2);console_cell(plus,12,0,89);console_cell(plus,11,31,88);
            console_cursor(28,0);console_put(65,3);console_cell(plus,12,0,89);
            console_cursor(27,31);console_put(90,2);
            ck(dut.ram_inst.ram[144]==0&&dut.ram_inst.ram[143]==0,"bottom wrap clears terminal and resets cursor");
            for(i=0;i<1024;i=i+1)ck(screen_word(plus,i)===expected[i],"banner preserved");
            for(i=1024;i<8192;i=i+1)ck(screen_word(plus,i)===0,"terminal completely cleared");
            for(i=0;i<8192;i=i+1)ck(screen_word(!plus,i)===(plus?16'ha55a:16'h5aa5),"inactive screen untouched by console");
            ck(dut.ram_inst.ram[6912]===16'hcafe,"font reservation bounds");
            if(plus)ck(irq_returns>old_irq,"timer continues during console clear");
        end
    endtask
    task shell_text(input logic plus,input integer row,input integer col,input string value);
        integer i;
        begin for(i=0;i<value.len();i=i+1)console_cell(plus,row,col+i,value[i]);end
    endtask
    task shell_release;
        integer limit;
        begin
            host_write(5,0);limit=0;
            while(dut.ram_inst.ram[23]!=0&&limit<10000)begin tick;limit=limit+1;end
            ck(limit<10000,"keyboard release sampled");
        end
    endtask
    task shell_key(input [15:0] code,input logic release_key);
        integer limit;
        reg [15:0] old_count;
        begin
            old_count=dut.ram_inst.ram[24];
            host_write(5,code);limit=0;
            while((dut.ram_inst.ram[156]===old_count||dut.ram_inst.ram[146]!==0||dut.ram_inst.ram[147]===1)&&limit<20000)begin tick;limit=limit+1;end
            ck(limit<20000,"CLI key consumed and renderer available");
            // Event-count publication precedes a possible echo request.
            // Let the entire guest handler and glyph rendering retire before
            // evaluating its pixels or submitting the next keyboard sample.
            repeat(1200)tick;
            if(release_key)shell_release();
        end
    endtask
    task shell_type(input string text);
        integer i;
        begin for(i=0;i<text.len();i=i+1)shell_key(text[i],1);end
    endtask
    task shell_done(input integer count,input integer outcome);
        integer limit;
        begin
            limit=0;
            while((dut.ram_inst.ram[155]!==1||dut.ram_inst.ram[187]!==count||dut.ram_inst.ram[146]!==0||dut.ram_inst.ram[147]===1)&&limit<1500000)begin tick;limit=limit+1;end
            ck(limit<1500000&&dut.ram_inst.ram[188]===outcome,"CLI completed response and prompt");
            ck(dut.ram_inst.ram[157]===0&&dut.ram_inst.ram[158]===0,"line reset after response");
        end
    endtask
    task shell_test(input logic plus);
        integer limit,i,old_irq,old_storage,old_count;
        begin
            limit=0;while(dut.ram_inst.ram[155]!==1&&limit<2000)begin tick;limit=limit+1;end
            ck(limit<2000,"native shell ready");
            old_irq=irq_returns;old_storage=guest_storage_writes;
            $display("shell help input plus=%0d",plus);$fflush();
            shell_type("hE");shell_key(129,1);shell_type("eLP");
            ck(dut.ram_inst.ram[157]==4,"edited input length");shell_text(plus,0,7,"heLP");
            shell_key(128,1);shell_done(1,1);
            shell_text(plus,1,0,"HELP VERSION");shell_text(plus,2,0,"ATLAS> ");
            $display("shell version input plus=%0d",plus);$fflush();
            shell_type("version");shell_key(128,1);shell_done(2,2);
            shell_text(plus,2,7,"version");shell_text(plus,3,0,"ATLAS OS 0.1");shell_text(plus,4,0,"ATLAS> ");
            $display("shell unknown input plus=%0d",plus);$fflush();
            shell_key("x",0);old_count=dut.ram_inst.ram[24];host_write(5,"x");repeat(500)tick;
            ck(dut.ram_inst.ram[24]==old_count&&dut.ram_inst.ram[157]==1,"held key not repeated");
            shell_release();shell_key("x",1);shell_key(8,1);
            ck(dut.ram_inst.ram[157]==1,"ASCII backspace edits");
            shell_text(plus,4,7,"x ");shell_key(128,1);shell_done(3,3);
            shell_text(plus,5,0,"UNKNOWN COMMAND");shell_text(plus,6,0,"ATLAS> ");
            for(i=0;i<25;i=i+1)shell_key(i%2?"B":"A",1);
            ck(dut.ram_inst.ram[157]==24&&dut.ram_inst.ram[158]==1,"bounded line overflow sticky");
            shell_key(128,1);shell_done(4,4);
            shell_text(plus,7,0,"LINE TOO LONG");shell_text(plus,8,0,"ATLAS> ");
            shell_key(10,1);shell_done(5,5);shell_text(plus,9,0,"ATLAS> ");
            ck(guest_storage_writes==old_storage,"basic shell never accesses sectors");
            repeat(70000)tick;
            ck(plus?(irq_returns>old_irq):(irq_returns==old_irq),"timer IRQ isolation while CLI active");
        end
    endtask
    task shell_command(input string text);
        begin shell_type(text);shell_key(128,1);end
    endtask
    task shell_fs_feed(input integer lba,inout integer id,input logic corrupt);
        integer i,limit;
        reg [15:0] data;
        begin
            @(negedge clk);ha=16;#1;limit=0;
            while(!(hr&1)&&limit<200000)begin tick;limit=limit+1;end
            ck(limit<200000,"native shell filesystem READ queued");
            claim_sector(lba,id);id=id+1;
            for(i=0;i<256;i=i+1)begin
                data=shell_image[lba*256+i];
                if(corrupt&&i==0)data=data^1;
                host_write(23,i);host_write(24,data);
            end
            host_write(22,2);
        end
    endtask
    task shell_fs_test(input logic plus);
        integer limit,id,old_writes,old_irq;
        begin
            limit=0;while(dut.ram_inst.ram[155]!==1&&limit<2000)begin tick;limit=limit+1;end
            ck(limit<2000,"filesystem shell ready");
            old_writes=guest_storage_writes;old_irq=irq_returns;
            shell_command("type A");shell_done(1,10);
            shell_text(plus,1,0,"MOUNT FIRST");
            ck(guest_storage_writes==old_writes,"TYPE before mount no storage writes");
            if(plus)begin host_write(20,32'h12345678);host_write(22,0);end
            shell_command("mount");
            if(!plus)begin
                shell_done(2,8);shell_text(plus,3,0,"STORAGE UNAVAILABLE");
                ck(guest_storage_writes==old_writes&&dut.ram_inst.ram[189]==0,"Classic mount unavailable");
            end else begin
                id=1;shell_fs_feed(0,id,0);shell_fs_feed(1,id,0);shell_done(2,6);
                ck(dut.ram_inst.ram[189]==1,"native mounted directory");
                shell_text(plus,3,0,"MOUNT OK");
                shell_command("type a");shell_fs_feed(1,id,0);shell_fs_feed(2,id,0);shell_done(3,7);
                shell_text(plus,5,0,"Hello");shell_text(plus,6,0,"World");shell_text(plus,7,0,"ATLAS> ");
                shell_command("TYPE MISSING");shell_fs_feed(1,id,0);shell_done(4,9);
                shell_text(plus,8,0,"NOT FOUND");
                shell_command("TYPE B");shell_fs_feed(1,id,0);shell_fs_feed(3,id,0);shell_done(5,7);
                console_cell(plus,10,0,"A");console_cell(plus,10,1,127);console_cell(plus,10,2,"B");
                shell_command("TYPE LARGE");shell_fs_feed(1,id,0);shell_done(6,12);
                shell_text(plus,12,0,"FILE TOO LARGE");
                shell_command("TYPE EMPTY");shell_fs_feed(1,id,0);shell_done(7,7);
                shell_text(plus,14,0,"ATLAS> ");
                old_writes=guest_storage_writes;shell_command("TYPE ../X");shell_done(8,11);
                shell_text(plus,15,0,"INVALID NAME");ck(guest_storage_writes==old_writes,"invalid name makes no sector request");
                shell_command("TYPE BAD");shell_fs_feed(1,id,0);shell_fs_feed(4,id,1);shell_done(9,13);
                shell_text(plus,17,0,"READ ERROR");ck(dut.ram_inst.ram[189]==0&&dut.ram_inst.ram[131]==0,"bad file not displayed and mount invalidated");
                @(negedge clk);ha=16;#1;ck(hr==32'h20,"shell completed without extra READ");
                ck(irq_returns>old_irq,"timer continues during MOUNT/TYPE");
            end
        end
    endtask
    task shell_dir_feed(input integer lba,inout integer id,input logic corrupt);
        integer i,limit;
        reg [15:0] data;
        begin
            @(negedge clk);ha=16;#1;limit=0;
            while(!(hr&1)&&limit<200000)begin tick;limit=limit+1;end
            ck(limit<200000,"native shell directory READ queued");
            claim_sector(lba,id);id=id+1;
            for(i=0;i<256;i=i+1)begin
                data=shell_dir_image[lba*256+i];
                if(corrupt&&i==15)data=data^1;
                host_write(23,i);host_write(24,data);
            end
            host_write(22,2);
        end
    endtask
    task page_command(input string name,input integer count);
        begin
            shell_type(name);shell_key(128,0);
            // Page clear is synchronous; release the physical key while
            // the CPU works and observe the sampled release after output.
            host_write(5,0);
            shell_done(count,16);shell_release();
        end
    endtask
    task shell_dir_test(input logic plus);
        integer id,limit,i,j,old_writes,old_irq;
        begin
            limit=0;while(dut.ram_inst.ram[155]!==1&&limit<2000)begin tick;limit=limit+1;end
            ck(limit<2000,"directory shell ready");
            old_writes=guest_storage_writes;old_irq=irq_returns;
            @(negedge clk);dut.ram_inst.ram[9216]=16'hbeef;
            shell_command("DIR");shell_done(1,10);shell_text(plus,1,0,"MOUNT FIRST");
            ck(guest_storage_writes==old_writes,"unmounted DIR no sector");
            if(plus)begin host_write(20,32'h12345678);host_write(22,0);end
            shell_command("MOUNT");
            if(!plus)begin
                shell_done(2,8);shell_text(plus,3,0,"STORAGE UNAVAILABLE");
                ck(guest_storage_writes==old_writes&&dut.ram_inst.ram[245]==0,"Classic no directory cache reads");
            end else begin
                id=1;shell_dir_feed(0,id,0);shell_dir_feed(1,id,0);shell_dir_feed(2,id,0);shell_done(2,6);
                ck(dut.ram_inst.ram[245]==17&&dut.ram_inst.ram[244]==7065,"validated cache count and end");
                for(i=0;i<17;i=i+1)for(j=0;j<9;j=j+1)
                    ck(dut.ram_inst.ram[6912+9*i+j]===shell_dir_image[256+16*i+1+j],"cache exact name words across sectors");
                old_writes=guest_storage_writes;
                page_command("DIR",3);
                for(i=0;i<16;i=i+1)shell_text(plus,i,0,$sformatf("F%03d",i));
                shell_text(plus,16,0,"MORE");shell_text(plus,17,0,"ATLAS> ");
                ck(dut.ram_inst.ram[246]==16,"continuation index");
                page_command("MORE",4);
                shell_text(plus,0,0,"F016");shell_text(plus,1,0,"ATLAS> ");
                ck(dut.ram_inst.ram[246]==17&&guest_storage_writes==old_writes,"last page cached, no I/O");
                shell_command("MORE");shell_done(5,17);shell_text(plus,2,0,"END OF DIRECTORY");
                shell_command("MOUNT");shell_dir_feed(0,id,0);shell_dir_feed(1,id,0);shell_dir_feed(2,id,1);
                shell_done(6,14);ck(dut.ram_inst.ram[245]==0&&dut.ram_inst.ram[189]==0,"failed directory invalidates cache");
                old_writes=guest_storage_writes;shell_command("DIR");shell_done(7,10);
                ck(guest_storage_writes==old_writes,"invalid cache never listed or read");
                ck(dut.ram_inst.ram[9216]===16'hbeef,"cache reservation bound");
                ck(irq_returns>old_irq,"timer continues during page clear");
            end
        end
    endtask
    task shell_run_feed(input integer lba,inout integer id,input logic corrupt);
        integer i,limit;
        reg [15:0] data;
        begin
            @(negedge clk);ha=16;#1;limit=0;
            while(!(hr&1)&&limit<200000)begin tick;limit=limit+1;end
            ck(limit<200000,"native RUN filesystem READ queued");
            claim_sector(lba,id);id=id+1;
            for(i=0;i<256;i=i+1)begin
                data=shell_run_image[lba*256+i];
                if(corrupt&&i==0)data=data^1;
                host_write(23,i);host_write(24,data);
            end
            host_write(22,2);
        end
    endtask
    task shell_run_test(input logic plus);
        integer id,limit,old_writes,old_irq;
        begin
            limit=0;while(dut.ram_inst.ram[155]!==1&&limit<2000)begin tick;limit=limit+1;end
            ck(limit<2000,"RUN shell ready");
            old_writes=guest_storage_writes;old_irq=irq_returns;
            @(negedge clk);dut.ram_inst.ram[9668]=16'hbeef;
            shell_command("RUN A.ATX");shell_done(1,10);shell_text(plus,1,0,"MOUNT FIRST");
            ck(guest_storage_writes==old_writes,"unmounted RUN no I/O");
            if(plus)begin host_write(20,32'h12345678);host_write(22,0);end
            shell_command("MOUNT");
            if(!plus)begin
                shell_done(2,8);shell_text(plus,3,0,"STORAGE UNAVAILABLE");
                ck(guest_storage_writes==old_writes,"Classic no sector traffic");
            end else begin
                id=1;shell_run_feed(0,id,0);shell_run_feed(1,id,0);shell_done(2,6);
                shell_command("run a.atx");shell_run_feed(1,id,0);shell_run_feed(2,id,0);shell_done(3,19);
                shell_text(plus,5,0,"AB");shell_text(plus,6,0,"RUN OK 0xFACE");
                ck(dut.ram_inst.ram[9217]==1&&dut.ram_inst.ram[9218]==16'hface&&
                   dut.ram_inst.ram[9219]==2&&dut.ram_inst.ram[9220]==6,"ATX successful result metadata");
                shell_command("RUN B.ATX");shell_run_feed(1,id,0);shell_run_feed(3,id,0);shell_done(4,24);
                shell_text(plus,8,0,"ATX OUTPUT");
                ck(dut.ram_inst.ram[9217]==6&&dut.ram_inst.ram[9218]==0&&dut.ram_inst.ram[9219]==0&&
                   dut.ram_inst.ram[189]==1,"ATX fault atomic output and mounted");
                shell_command("RUN D.ATX");shell_run_feed(1,id,0);shell_run_feed(5,id,0);shell_done(5,20);
                shell_text(plus,10,0,"ATX FORMAT");
                shell_command("TYPE T.TXT");shell_run_feed(1,id,0);shell_run_feed(6,id,0);shell_done(6,7);
                shell_text(plus,12,0,"TEXT");
                shell_command("RUN MISSING");shell_run_feed(1,id,0);shell_done(7,9);
                shell_text(plus,14,0,"NOT FOUND");
                old_writes=guest_storage_writes;shell_command("RUN ../X");shell_done(8,11);
                shell_text(plus,16,0,"INVALID NAME");ck(guest_storage_writes==old_writes,"bad name no READ");
                shell_command("RUN C.ATX");shell_run_feed(1,id,0);shell_run_feed(4,id,1);shell_done(9,13);
                shell_text(plus,18,0,"READ ERROR");
                ck(dut.ram_inst.ram[9217]==0&&dut.ram_inst.ram[9218]==0&&dut.ram_inst.ram[9219]==0&&dut.ram_inst.ram[189]==0,"checksum fault never runs VM");
                ck(dut.ram_inst.ram[9668]==16'hbeef,"program workspace boundary");
                ck(irq_returns>old_irq,"timer continues during RUN");
            end
        end
    endtask
    task boot_mode(input logic plus,input logic fault);
        integer old_retired,old_writes,i,limit;
        begin
            board_reset(plus);inject_failure=fault;
            // Deliberately dirty workspace and both framebuffer stores before RUN.
            for(i=0;i<256;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
            for(i=0;i<8192;i=i+1)begin dut.ram_inst.framebuffer[i]=16'ha55a;words[i]=16'h5aa5;end
            dut.ram_inst.ram[256]=16'h1234;
            dut.ram_inst.ram[4096]=16'h4321;
            old_retired=retired;old_writes=native_writes;
            ck(dut.hps_cpu_halt&&dut.cpu_pc==0,"boot hold");
            for(i=0;i<ROM_WORDS;i=i+1)load_word(i,rom[i]);
            host_write(0,1);repeat(10)tick;
            ck(retired==old_retired&&dut.hps_cpu_halt,"no execution during load/reset");
            host_write(0,6);limit=0;
            while(dut.ram_inst.ram[16]!==16'h1601&&dut.ram_inst.ram[16]!==16'h1602&&dut.ram_inst.ram[16]!==16'h16ff&&limit<1000000)begin tick;limit=limit+1;end
            ck(limit<1000000,"bounded guest boot");
            ck(dut.ram_inst.ram[16]==(fault?16'h16ff:plus?16'h1601:16'h1602),"ABI mode status");
            ck(dut.bank_window.bank_index==0&&!dut.bank_window.write_protect,"bank restored");
            if(!fault)begin
                ck(dut.ram_inst.ram[0]==256,"SP initialized");
                ck(dut.ram_inst.ram[17]==1&&dut.ram_inst.ram[18]==0&&dut.ram_inst.ram[19]==0,"ABI version, storage not armed, reserved");
                for(i=1;i<=4;i=i+1)ck(dut.ram_inst.ram[i]===16'h0000,"VM segment base");
                for(i=11;i<=15;i=i+1)ck(dut.ram_inst.ram[i]===16'h0000,"bootstrap scratch clear");
                for(i=20;i<256;i=i+1)ck(dut.ram_inst.ram[i]===16'h0000,"kernel workspace clear");
                ck(dut.ram_inst.ram[256]==16'h1234&&dut.ram_inst.ram[4096]==16'h4321,"application memory untouched");
                ck(!dut.irq_ctrl.enable&&dut.irq_ctrl.mask==0&&!dut.irq_in_service,"interrupts disabled");
                for(i=0;i<8192;i=i+1)begin
                    ck((plus?words[i]:dut.ram_inst.framebuffer[i])===expected[i],"all rendered words");
                    ck((plus?dut.ram_inst.framebuffer[i]:words[i])===(plus?16'ha55a:16'h5aa5),"inactive screen untouched");
                end
                ck(plus?(native_writes-old_writes>=8192):(native_writes==old_writes),"native writes only in Plus");
            end else ck(words[0]==16'h5aa5,"injected failed clear detected");
            repeat(20)tick;
            ck(dut.ram_inst.ram[16]==(fault?16'h16ff:plus?16'h1601:16'h1602),"idle status stable");
            if(SERVICES&&!fault)begin if(CONSOLE)console_ready(plus);if(SHELL_RUN)shell_run_test(plus);else if(SHELL_DIR)shell_dir_test(plus);else if(SHELL_FS)shell_fs_test(plus);else if(SHELL)shell_test(plus);else begin service_test(plus);if(STORAGE)storage_test(plus);if(CONSOLE)console_test(plus);else if(FILE_READ)file_test(plus);else if(LOOKUP)lookup_test(plus);else if(DIRECTORY)directory_test(plus);else if(FILESYSTEM)filesystem_test(plus);end end
            else begin
                ck(!dut.irq_ctrl.enable&&dut.irq_ctrl.mask==0,"IRQ remains masked");
                if(fault)ck(dut.ram_inst.ram[20]==0,"failure never activates services");
            end
            $display("mode=%0d fault=%0d cycles=%0d ROM=%0d words",plus,fault,limit,ROM_WORDS);
        end
    endtask
    initial begin
        if(!$value$plusargs("ROM=%s",rom_path)||!$value$plusargs("SCREEN=%s",screen_path))$fatal(1,"missing fixture");
        $readmemh(rom_path,rom);$readmemh(screen_path,expected);
        if(FILESYSTEM&&!DIRECTORY)begin if(!$value$plusargs("FS_HEADERS=%s",fs_path))$fatal(1,"missing filesystem fixtures");$readmemh(fs_path,fs_headers);end
        if(DIRECTORY&&!LOOKUP)begin if(!$value$plusargs("DIR_IMAGES=%s",dir_path))$fatal(1,"missing directory fixtures");$readmemh(dir_path,dir_images);end
        if(LOOKUP&&!FILE_READ)begin if(!$value$plusargs("LOOKUP_IMAGE=%s",lookup_path))$fatal(1,"missing lookup fixture");$readmemh(lookup_path,lookup_image);end
        if(FILE_READ&&!CONSOLE)begin if(!$value$plusargs("FILE_IMAGE=%s",file_path))$fatal(1,"missing file fixture");$readmemh(file_path,file_image);end
        if(CONSOLE)begin if(!$value$plusargs("CONSOLE_FONT=%s",console_font_path))$fatal(1,"missing font fixture");$readmemh(console_font_path,console_font);end
        if(SHELL_FS&&!SHELL_DIR)begin if(!$value$plusargs("SHELL_IMAGE=%s",shell_image_path))$fatal(1,"missing shell filesystem fixture");$readmemh(shell_image_path,shell_image);end
        if(SHELL_RUN)begin if(!$value$plusargs("SHELL_RUN_IMAGE=%s",shell_run_path))$fatal(1,"missing RUN fixture");$readmemh(shell_run_path,shell_run_image);end
        else if(SHELL_DIR)begin if(!$value$plusargs("SHELL_DIR_IMAGE=%s",shell_dir_path))$fatal(1,"missing shell directory fixture");$readmemh(shell_dir_path,shell_dir_image);end
        repeat(4)tick;@(negedge clk);port_rst=0;enable_request=1;tick;@(negedge clk);enable_request=0;
        ck(enabled&&!config_rejected,"synthetic verified capability");
        boot_mode(0,0);
        boot_mode(1,0);
        boot_mode(1,1);
        $display("PASS Atlas guest cold bootstrap %0d checks",checks);$finish;
    end
    initial begin #500000000;$fatal(1,"boot timeout");end
endmodule

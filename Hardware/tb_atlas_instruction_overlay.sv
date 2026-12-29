// Isolated real Hack CPU + banked instruction store. No physical MMIO.
`timescale 1ns/1ps
module tb_atlas_instruction_overlay;
    reg clk=0,rst=1,cpu_reset=0,host_hold=1,hack_plus=1,hold=0;
    always #5 clk=~clk;
    localparam [15:0] SEL=16'h64a0,RET=16'h6475; // fixture only
    localparam [4:0] BEGIN_LOAD=1,WRITE_WORD=2,CHECK_WORD=4,COMMIT=8,ABORT_LOAD=16;
    reg [4:0] cmd=0;
    reg [2:0] load_pages=0;
    reg [15:0] load_addr=0,load_data=0;
    wire ready,blocked,active,pending,load_fault,select_fault,irq_fault;
    wire [2:0] pages;
    wire [1:0] selected;
    wire [15:0] written,verified,selector,instr,ma,mo;
    wire [14:0] pc;
    wire mw,valid,retire,accept,returned,context_valid;
    wire cpu_rst=rst||cpu_reset||blocked;
    reg [15:0] mem[0:16383],fixture[0:57343];
    reg [1023:0] path;
    integer checks=0,accepts=0,returns=0,retires=0,stores=0;
    reg test_irq=0,bad_irq=0;
    wire raw_irq=bad_irq||(test_irq&&((pc==15'h6001&&accepts==0)||(pc==15'h0023&&accepts==1)));
    wire [14:0] vector=bad_irq?15'h6000:15'h0100;
    wire forwarded;
    wire [15:0] mem_in=ma==SEL?selector:(ma<16384?mem[ma[13:0]]:16'd0);
    atlas_instruction_overlay dut(.clk(clk),.rst(rst),.cpu_reset(cpu_reset),
        .hack_plus(hack_plus),.host_hold(host_hold),.load_cmd(cmd),.load_pages(load_pages),
        .load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),
        .load_active(active),.verify_pending(pending),.loader_fault(load_fault),
        .written_words(written),.verified_words(verified),.published_pages(pages),
        .pc(pc),.instruction(instr),.selector_write(mw&&ma==SEL),.selector_wdata(mo),
        .selector_rdata(selector),.selected_page(selected),.selector_fault(select_fault),
        .irq_context_valid(context_valid),.irq_request(raw_irq),.irq_vector(vector),
        .irq_forward(forwarded),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
        .clk(clk),.rst(cpu_rst),.hold(hold),.instruction(instr),.mem_in(mem_in),
        .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(valid),
        .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),
        .irq_mode(hack_plus),.irq_valid(forwarded),.irq_vector(vector),
        .irq_accept(accept),.irq_return_request(mw&&ma==RET&&mo[0]),
        .irq_return_commit(returned),.irq_context_valid(context_valid));
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s pc=%h sel=%d ready=%b active=%b written=%d verified=%d",msg,pc,selected,ready,active,written,verified);end
    endtask
    always @(posedge clk) begin
        if(mw&&ma<16384)begin mem[ma[13:0]]<=mo;stores=stores+1;end
        if(accept)accepts=accepts+1;
        if(returned)returns=returns+1;
        if(retire)begin
            retires=retires+1;
            ck(ready&&!blocked,"retirement without published image");
            ck(instr===fixture[pc+((hack_plus&&pc>=15'h6000)?8192*selected:0)],"exact instruction on every retirement");
        end
    end
    task idle_edge;
        begin @(negedge clk);cmd=0;@(posedge clk);#1;end
    endtask
    task command(input [4:0] c,input [2:0] n,input [15:0] a,d);
        begin @(negedge clk);cmd=c;load_pages=n;load_addr=a;load_data=d;
            @(posedge clk);#1;end
    endtask
    task begin_image(input integer n);
        begin command(BEGIN_LOAD,n,0,0);ck(active&&!ready&&blocked&&!load_fault&&pages==0,"begin revokes publication");end
    endtask
    task write_image(input integer total);
        integer i;
        begin
            for(i=0;i<total;i=i+1)begin
                command(WRITE_WORD,0,i,fixture[i]);
                ck(active&&!ready&&written==i+1&&verified==0&&!pending,"sequential write");
            end
        end
    endtask
    task verify_image(input integer total,input integer corrupt);
        integer i;
        begin
            for(i=0;i<total;i=i+1)begin
                command(CHECK_WORD,0,i,fixture[i]^(i==corrupt?16'h1:16'h0));
                ck(active&&!ready&&pending&&verified==i,"synchronous readback pending");
                idle_edge;
                if(i==corrupt)begin ck(!ready&&!active&&blocked&&load_fault,"mismatch revokes all");end
                else ck(active&&!ready&&!pending&&verified==i+1,"readback verified");
            end
        end
    endtask
    task publish(input integer n);
        begin command(COMMIT,0,0,0);ck(ready&&!active&&blocked&&pages==n&&!load_fault,"commit exact image while held");idle_edge;end
    endtask
    task release_cpu(input logic plus_mode);
        begin @(negedge clk);cmd=0;hack_plus=plus_mode;host_hold=0;cpu_reset=0;
            @(posedge clk);#1;ck(ready&&!blocked&&selected==0,"release verified baseline");end
    endtask
    task hold_cpu;
        begin @(negedge clk);host_hold=1;cmd=0;test_irq=0;bad_irq=0;hold=0;
            @(posedge clk);#1;ck(blocked&&selected==0&&pc==0,"trusted hold selects baseline and blocks CPU");end
    endtask
    task await_valid_pc(input [14:0] want);
        integer waited;
        begin waited=0;
            while(!(valid&&pc==want))begin
                @(negedge clk);#1;waited=waited+1;if(waited>2000)$fatal(1,"PC timeout target %h actual %h",want,pc);
            end
        end
    endtask
    task wait_end;
        begin await_valid_pc(15'h0200);end
    endtask
    integer total;
    initial begin
        if(!$value$plusargs("fixture=%s",path))$fatal(1,"fixture required");
        $readmemh(path,fixture);
        for(integer i=0;i<16384;i=i+1)mem[i]=0;
        repeat(3)@(negedge clk);rst=0;
        ck(!ready&&blocked&&!active&&selected==0,"cold reset blocked");
        // Invalid load commands, size, order, concurrent and stale operations.
        command(WRITE_WORD,0,0,0);ck(load_fault&&!ready&&!active,"write without begin");
        command(BEGIN_LOAD,0,0,0);ck(load_fault&&!active,"zero page image rejected");
        command(BEGIN_LOAD,5,0,0);ck(load_fault&&!active,"five pages rejected");
        begin_image(1);command(WRITE_WORD,0,1,fixture[1]);ck(load_fault&&!active&&!ready,"missing word rejected");
        begin_image(1);command(WRITE_WORD,0,0,fixture[0]);command(WRITE_WORD,0,0,fixture[0]);ck(load_fault&&!active,"duplicate address rejected");
        begin_image(1);command(CHECK_WORD,0,0,fixture[0]);ck(load_fault&&!active,"verify before full write rejected");
        begin_image(1);command(COMMIT,0,0,0);ck(load_fault&&!active&&!ready,"early commit rejected");
        begin_image(1);command(BEGIN_LOAD|WRITE_WORD,1,0,0);ck(load_fault&&!active,"multi-command rejected");
        begin_image(1);command(ABORT_LOAD,0,0,0);ck(!active&&!ready&&blocked,"explicit abort");
        begin_image(1);@(negedge clk);cmd=0;host_hold=0;@(posedge clk);#1;ck(load_fault&&!active&&!ready&&blocked,"premature release blocked");
        hold_cpu;
        // Last word verification mismatch must revoke all 32768 words.
        begin_image(1);write_image(32768);verify_image(32768,32767);
        // Pending check may not be overlapped; full data already staged.
        begin_image(1);write_image(32768);command(CHECK_WORD,0,0,fixture[0]);
        command(CHECK_WORD,0,1,fixture[1]);ck(load_fault&&!active&&!ready,"overlap check rejected");
        // One complete page image: Classic and Plus both use physical page zero;
        // request page1 in Plus is rejected, never aliases to stale pages.
        begin_image(1);write_image(32768);verify_image(32768,-1);publish(1);
        release_cpu(1);wait_end;ck(mem[16]==100&&selected==0&&select_fault,"unpublished bank refused");
        hold_cpu;
        // Count boundaries and early commit after all writes but no readback.
        begin_image(2);write_image(40960);command(COMMIT,0,0,0);
        ck(load_fault&&!ready&&!active,"full writes alone cannot publish");
        begin_image(3);write_image(49152);command(WRITE_WORD,0,49152,16'hffff);
        ck(load_fault&&!ready&&!active,"out-of-range final write rejected");
        // Valid two/three-page image publishes exactly that count.
        begin_image(2);write_image(40960);verify_image(40960,-1);publish(2);
        release_cpu(0);wait_end;ck(ready&&pages==2&&selected==0,"two page publication");hold_cpu;
        begin_image(3);write_image(49152);verify_image(49152,-1);publish(3);
        release_cpu(0);wait_end;ck(ready&&pages==3&&selected==0,"three page publication");hold_cpu;
        // Four pages: all 57344 words read back; no writes beyond range.
        begin_image(4);write_image(57344);verify_image(57344,-1);publish(4);
        release_cpu(0);wait_end;ck(mem[16]==100&&mem[17]==0&&selected==0&&!select_fault&&!irq_fault,"Classic bank0 and inert selector");
        // Unauthorized running loader command is ignored, ready retained.
        command(WRITE_WORD,0,0,16'hffff);ck(ready&&!active&&load_fault&&!blocked,"live loader write refused");
        hold_cpu;
        // Reset-retire test: exact selector commit during a five-clock stall.
        accepts=0;returns=0;
        @(negedge clk);hack_plus=1;host_hold=0;cmd=0;test_irq=1;bad_irq=1;
        await_valid_pc(0);ck(!forwarded&&!accept,"overlay IRQ vector rejected");
        @(posedge clk);#1;ck(irq_fault,"bad vector diagnostic");
        @(negedge clk);bad_irq=0;
        await_valid_pc(3);hold=1;#1;
        repeat(5)begin @(posedge clk);#1;ck(!mw&&!retire&&selected==0&&pc==3,"held selector not committed");end
        @(negedge clk);hold=0;#1;ck(mw&&ma==SEL&&mo==1,"retiring selector write");
        @(posedge clk);#1;ck(selected==1,"page 1 selected");
        wait_end;ck(mem[16]==100&&mem[17]==101&&mem[18]==202&&mem[19]==303,"all overlay entries and page0 return");
        ck(mem[30]==3&&mem[31]==2&&mem[32]==2&&accepts==2&&returns==2,"IRQ common vector and preserved bank, exactly twice");
        ck(selected==0&&select_fault&&irq_fault&&!context_valid,"illegal selection ignored; final bank zero");
        // Last physical word executes at logical PC 0x7fff, then wraps.
        @(negedge clk);mem[40]=1;test_irq=0;
        await_valid_pc(15'h7fff);ck(selected==3&&instr==16'h5a5a,"last bank word exact");
        @(posedge clk);#1;ck(pc==0&&cpu.reg_a==16'h5a5a&&selected==3,"15-bit PC wraps, bank unchanged");
        // CPU reset preserves verified image, returns to page zero, even
        // from the last bank. Board reset invalidates it.
        @(negedge clk);cpu_reset=1;test_irq=0;@(posedge clk);#1;
        ck(ready&&selected==0&&pc==0&&!context_valid&&!select_fault&&!irq_fault,"warm reset retains image");
        @(negedge clk);rst=1;@(posedge clk);#1;ck(!ready&&blocked&&pages==0,"cold reset revokes image");
        $display("PASS verified instruction overlay %0d checks, %0d CPU retires, %0d RAM stores, %0d IRQ entries and returns",checks,retires,stores,accepts);
        $finish;
    end
    initial begin #40000000;$fatal(1,"overlay timeout");end
endmodule

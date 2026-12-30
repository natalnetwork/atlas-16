// Source-only eight-bank contract; no physical loader or board interface.
`timescale 1ns/1ps
module tb_atlas_instruction_overlay8;
    reg clk=0,rst=1,cpu_reset=0,hack_plus=1,host_hold=1;
    always #5 clk=~clk;
    localparam integer TOTAL=90112;
    localparam [4:0] BEGIN_LOAD=1,WRITE_WORD=2,CHECK_WORD=4,COMMIT=8,ABORT_LOAD=16;
    reg [4:0] cmd=0;
    reg [3:0] load_pages=0;
    reg [16:0] load_addr=0;
    reg [15:0] load_data=0,selector_wdata=0;
    reg [14:0] pc=0,irq_vector=0;
    reg selector_write=0,irq_request=0,irq_context_valid=0;
    wire ready,blocked,active,pending,load_fault,select_fault,irq_fault,irq_forward;
    wire [3:0] pages;
    wire [2:0] selected;
    wire [16:0] written,verified;
    wire [15:0] readback,selector,instr;
    atlas_instruction_overlay #(.MAX_PAGES(8)) dut(
        .clk(clk),.rst(rst),.cpu_reset(cpu_reset),.hack_plus(hack_plus),
        .host_hold(host_hold),.load_cmd(cmd),.load_pages(load_pages),
        .load_addr(load_addr),.load_data(load_data),.image_ready(ready),
        .cpu_blocked(blocked),.load_active(active),.verify_pending(pending),
        .loader_fault(load_fault),.written_words(written),.verified_words(verified),
        .verified_read_data(readback),.published_pages(pages),.pc(pc),.instruction(instr),
        .selector_write(selector_write),.selector_wdata(selector_wdata),
        .selector_rdata(selector),.selected_page(selected),.selector_fault(select_fault),
        .irq_context_valid(irq_context_valid),.irq_request(irq_request),
        .irq_vector(irq_vector),.irq_forward(irq_forward),.irq_fault(irq_fault));
    integer checks=0;
    function automatic [15:0] word_at(input integer a);
        // High addresses differ even from their sixteen-bit aliases.
        word_at=(a*73)^16'ha5a5^(a>>16)*16'h6b7d;
    endfunction
    task ck(input logic ok,input string msg);
        checks=checks+1;
        if(ok!==1'b1)$fatal(1,"%s written=%h verified=%h selected=%d pages=%d",msg,written,verified,selected,pages);
    endtask
    task command(input [4:0] c,input [3:0] n,input [16:0] a,input [15:0] d);
        @(negedge clk);cmd=c;load_pages=n;load_addr=a;load_data=d;
        @(posedge clk);#1;
    endtask
    task begin_image(input integer n);
        command(BEGIN_LOAD,n,0,0);
        ck(active&&!ready&&blocked&&!load_fault&&pages==0,"begin revokes publication");
    endtask
    task write_image(input integer total);
        for(integer i=0;i<total;i=i+1)begin
            command(WRITE_WORD,0,i,word_at(i));
            ck(active&&!ready&&written==i+1&&verified==0&&!pending,"exact 17-bit sequential write");
        end
    endtask
    task check_image(input integer total,input integer corrupt);
        for(integer i=0;i<total;i=i+1)begin
            command(CHECK_WORD,0,i,word_at(i)^(i==corrupt?16'h1:16'h0));
            ck(active&&!ready&&pending&&verified==i,"exact 17-bit pending check");
            command(0,0,0,0);
            if(i==corrupt)ck(!ready&&!active&&blocked&&load_fault,"mismatch revokes all");
            else ck(active&&!ready&&!pending&&verified==i+1&&readback==word_at(i),"exact readback verified");
        end
    endtask
    task publish(input integer n);
        command(COMMIT,0,0,0);
        ck(ready&&!active&&blocked&&pages==n&&!load_fault,"exact publication");
        @(negedge clk);cmd=0;host_hold=0;
        @(posedge clk);#1;ck(ready&&!blocked&&selected==0,"release page zero");
    endtask
    task fetch(input [14:0] logical_pc,input integer physical_addr);
        @(negedge clk);pc=logical_pc;
        @(posedge clk);#1;ck(instr===word_at(physical_addr),"exact synchronous fetch");
    endtask
    task select_page(input [15:0] value,input [2:0] want,input [14:0] from_pc,input logic in_irq);
        @(negedge clk);pc=from_pc;irq_context_valid=in_irq;selector_wdata=value;selector_write=1;
        @(posedge clk);#1;ck(selected==want&&selector==want,"selector valid or rejected without alias");
        @(negedge clk);selector_write=0;irq_context_valid=0;
    endtask
    task hold_cpu;
        @(negedge clk);host_hold=1;cmd=0;
        @(posedge clk);#1;ck(blocked&&selected==0,"hold returns to page zero");
    endtask
    initial begin
        repeat(3)@(negedge clk);rst=0;
        ck(!ready&&blocked&&!active&&selected==0,"cold reset blocked");
        command(BEGIN_LOAD,0,0,0);ck(load_fault&&!active,"zero pages rejected");
        command(BEGIN_LOAD,9,0,0);ck(load_fault&&!active,"nine pages rejected");
        command(BEGIN_LOAD,15,0,0);ck(load_fault&&!active,"fifteen pages rejected");
        begin_image(8);command(WRITE_WORD,0,0,word_at(0));
        @(negedge clk);cmd=0;host_hold=0;
        @(posedge clk);#1;ck(!ready&&blocked&&!active&&load_fault,"early release fail closed");
        hold_cpu;
        begin_image(8);write_image(65536);
        command(WRITE_WORD,0,0,word_at(65536));
        ck(!ready&&!active&&load_fault,"wrapped sixteen-bit address rejected");
        begin_image(8);write_image(TOTAL);
        command(WRITE_WORD,0,TOTAL,0);
        ck(!ready&&!active&&load_fault,"one-past-end write rejected");
        begin_image(8);write_image(TOTAL);
        command(COMMIT,0,0,0);ck(!ready&&!active&&load_fault,"write-only commit refused");
        begin_image(8);write_image(TOTAL);check_image(TOTAL,TOTAL-1);
        ck(verified==TOTAL-1&&!ready&&blocked&&load_fault,"last high-address mismatch fail closed");
        begin_image(8);write_image(TOTAL);check_image(TOTAL,-1);publish(8);
        for(integer bank=0;bank<8;bank=bank+1)begin
            select_page(bank,bank,0,0);
            fetch(15'h0000,0);fetch(15'h5fff,24575);
            fetch(15'h6000,24576+8192*bank);fetch(15'h7fff,32767+8192*bank);
        end
        select_page(8,7,0,0);ck(select_fault,"out of range selector");
        select_page(16'h8000,7,0,0);
        select_page(16'h0100,7,0,0);
        select_page(0,7,15'h6000,0);
        select_page(0,7,0,1);
        fetch(15'h7fff,TOTAL-1);
        @(negedge clk);irq_request=1;irq_vector=15'h5fff;#1;
        ck(irq_forward,"common vector allowed");
        @(negedge clk);irq_vector=15'h6000;#1;ck(!irq_forward,"overlay vector rejected");
        @(posedge clk);#1;ck(irq_fault&&selected==7,"IRQ fault and page retained");
        @(negedge clk);irq_request=0;cpu_reset=1;
        @(posedge clk);#1;ck(ready&&pages==8&&selected==0&&!select_fault&&!irq_fault,"CPU reset preserves image");
        @(negedge clk);cpu_reset=0;
        select_page(7,7,0,0);fetch(15'h7fff,TOTAL-1);
        @(negedge clk);hack_plus=0;
        @(posedge clk);#1;ck(selected==0&&selector==0,"Classic baseline");
        fetch(15'h7fff,32767);
        command(WRITE_WORD,0,17'h15fff,0);ck(ready&&!active&&load_fault,"running write refused");
        @(negedge clk);cmd=0;hack_plus=1;
        select_page(7,7,0,0);fetch(15'h7fff,TOTAL-1);
        hold_cpu;
        // A shorter replacement cannot select old physical pages.
        begin_image(1);write_image(32768);check_image(32768,-1);publish(1);
        select_page(7,0,0,0);ck(select_fault&&pages==1,"unpublished page ignored");
        fetch(15'h7fff,32767);
        // All intermediate legal counts, including exactly 0x10000 words.
        for(integer n=2;n<8;n=n+1)begin
            hold_cpu;begin_image(n);write_image(24576+8192*n);
            check_image(24576+8192*n,-1);publish(n);
            select_page(n-1,n-1,0,0);
            fetch(15'h7fff,24576+8192*n-1);
            select_page(n,n-1,0,0);
            ck(select_fault&&pages==n,"unpublished next page refused");
        end
        @(negedge clk);rst=1;@(posedge clk);#1;
        ck(!ready&&blocked&&pages==0&&selected==0,"board reset revokes image");
        $display("PASS eight-bank isolated overlay %0d checks",checks);
        $finish;
    end
    initial begin #30000000;$fatal(1,"eight-bank overlay timeout");end
endmodule

// Candidate only: actual synchronous CPU + existing storage in flat Classic
// mode. No HPS authority, board or provider. The fixture owns loader hold.
`timescale 1ns/1ps
module tb_atlas_classic_flat_overlay;
    reg clk=0,rst=1,cpu_reset=0,host_hold=1,hack_plus=0;
    always #5 clk=~clk;
    localparam integer WORDS=32768;
    reg [4:0] cmd=0;
    reg [3:0] load_pages=0;
    reg [16:0] load_addr=0;
    reg [15:0] load_data=0;
    wire ready,blocked,active,pending,load_fault,sel_fault,irq_fault;
    wire [3:0] pages;
    wire [2:0] selected;
    wire [16:0] written,verified;
    wire [15:0] selector,instr,ma,mo;
    wire [14:0] pc;
    wire mw,valid,retire,accept,returned,context_valid,forwarded;
    reg [15:0] fixture[0:WORDS-1],mem[0:16383],screen[0:8191];
    integer checks=0,retires=0,wraps=0;
    reg [1023:0] fixture_path;
    wire [15:0] mi=ma<16'h4000 ? mem[ma[13:0]]:ma<16'h6000 ? screen[ma[12:0]]:ma==16'h6000 ? 16'h0041:0;
    atlas_instruction_overlay #(.MAX_PAGES(8),.ALLOW_CLASSIC_FLAT(1)) dut(
       .clk(clk),.rst(rst),.cpu_reset(cpu_reset),.hack_plus(hack_plus),.host_hold(host_hold),
       .load_cmd(cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
       .image_ready(ready),.cpu_blocked(blocked),.load_active(active),.verify_pending(pending),
       .loader_fault(load_fault),.written_words(written),.verified_words(verified),
       .verified_read_data(),.published_pages(pages),.pc(pc),.instruction(instr),
       .selector_write(1'b1),.selector_wdata(16'd7),.selector_rdata(selector),
       .selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(context_valid),
       .irq_request(1'b1),.irq_vector(15'h0100),.irq_forward(forwarded),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
       .clk(clk),.rst(rst||cpu_reset||blocked),.hold(1'b0),.instruction(instr),.mem_in(mi),
       .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(valid),
       .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),.irq_mode(hack_plus),
       .irq_valid(forwarded),.irq_vector(15'h100),.irq_accept(accept),
       .irq_return_request(1'b0),.irq_return_commit(returned),.irq_context_valid(context_valid));
    task ck(input logic yes,input string msg);
       checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h ready=%b blocked=%b write=%d verify=%d plus=%b",msg,pc,ready,blocked,written,verified,hack_plus);
    endtask
    always @(posedge clk)begin
       if(mw&&ma<16'h4000)mem[ma[13:0]]<=mo;
       if(mw&&ma>=16'h4000&&ma<16'h6000)screen[ma[12:0]]<=mo;
       if(retire)begin
           retires=retires+1;ck(!hack_plus&&ready&&!blocked,"classic retirement only");
           ck(instr===fixture[pc],"exact flat PC instruction");
           ck(!forwarded&&!accept&&!returned&&!context_valid&&selected==0&&selector==0&&!sel_fault&&!irq_fault,"no bank or interrupt extensions");
           if(pc==15'h7fff)wraps=wraps+1;
       end
    end
    task command(input [4:0] c,input [3:0] n,input [16:0] a,input [15:0] d);
       @(negedge clk);cmd=c;load_pages=n;load_addr=a;load_data=d;@(posedge clk);#1;
    endtask
    task clear;
       @(negedge clk);rst=1;host_hold=1;cmd=0;@(posedge clk);#1;
       @(negedge clk);rst=0;@(posedge clk);#1;
    endtask
    initial begin
       for(integer i=0;i<WORDS;i++)fixture[i]=0;
       for(integer i=0;i<16384;i++)mem[i]=0;
       for(integer i=0;i<8192;i++)screen[i]=0;
       // Original Hack program: go to high flat ROM, copy KBD to SCREEN,
       // record marker at RAM16, jump to highest ROM word, wrap PC.
       fixture[0]=16'h6000;fixture[1]=16'hea87; // @24576; 0;JMP
       fixture[24576]=16'h6000;fixture[24577]=16'hfc10; // @KBD; D=M
       fixture[24578]=16'h4000;fixture[24579]=16'he308; // @SCREEN; M=D
       fixture[24580]=16'h3039;fixture[24581]=16'hec10; // @12345; D=A
       fixture[24582]=16'h0010;fixture[24583]=16'he308; // @16; M=D
       fixture[24584]=16'h7fff;fixture[24585]=16'hea87; // @32767; 0;JMP
       fixture[32767]=16'h0141; // @321, next PC 0
       if($value$plusargs("fixture=%s",fixture_path))$readmemh(fixture_path,fixture);
       repeat(3)@(negedge clk);rst=0;
       command(1,2,0,0);ck(load_fault&&!active&&!ready&&blocked,"classic rejects two pages");
       command(1,1,0,0);ck(active&&!ready&&blocked,"classic single page begins");
       command(2,0,0,fixture[0]);ck(written==1,"start write");
       @(negedge clk);hack_plus=1;cmd=2;load_addr=1;load_data=16'hbeef;
       @(posedge clk);#1;ck(load_fault&&!active&&!ready&&blocked&&written==1&&dut.rom_mem[1]!==16'hbeef,"mode change midload revokes/blocks and does not write");
       @(negedge clk);hack_plus=0;cmd=0;
       clear;command(1,1,0,0);ck(active&&!ready&&blocked,"fresh classic image");
       for(integer i=0;i<WORDS;i++)begin
           command(2,0,i,fixture[i]);ck(written==i+1&&active&&!ready,"write complete flat ROM");
       end
       for(integer i=0;i<WORDS;i++)begin
           command(4,0,i,fixture[i]);ck(pending&&verified==i,"readback pending");
           command(0,0,0,0);ck(active&&!pending&&verified==i+1,"verify complete flat ROM");
       end
       command(8,0,0,0);ck(ready&&blocked&&pages==1,"commit while held");
       @(negedge clk);cmd=0;host_hold=0;
       wait(wraps==1);#1;
       ck(mem[16]==12345&&screen[0]==16'h0041,"classic KBD/screen and RAM operation");
       ck(pc==0&&cpu.reg_a==321&&retires>=10,"actual PC wrap flat image");
       @(negedge clk);hack_plus=1;#1;ck(blocked,"wrong published mode blocks immediately");
       @(posedge clk);#1;ck(!ready&&blocked&&load_fault,"wrong mode revokes published image");
       @(negedge clk);hack_plus=0;@(posedge clk);#1;ck(!ready&&blocked,"return to old mode cannot resurrect image");
       clear;hack_plus=1;command(1,8,0,0);ck(active&&!load_fault,"native eight-page loader unchanged");
       @(negedge clk);hack_plus=0;cmd=0;@(posedge clk);#1;ck(!active&&blocked&&load_fault,"native candidate cannot become Classic");
       $display("PASS Classic one-page protected overlay %0d checks, %0d actual retires",checks,retires);$finish;
    end
    initial begin #5000000;$fatal(1,"Classic timeout");end
endmodule

// Real Hack CPU native assembly -> retired MMIO -> dual-bank text mode.
// Behavioral instruction/data RAM for this experiment, not board signoff.
`timescale 1ns/1ps
module tb_atlas_854_text_cpu;
 reg sys_clk=0,pixel_clk=0,sys_rst=1,pixel_rst=1;
 always #10 sys_clk=~sys_clk;
 always #6.734006734 pixel_clk=~pixel_clk;
 wire [14:0] pc;wire [15:0] addr,dataout;wire write_enable,retire;
 reg [15:0] rom[0:32767],ram[0:16383];
 wire selected=addr[15:2]==14'h1820;
 wire [15:0] cpu_rdata;
 wire [15:0] datain=addr<16384?ram[addr]:selected?cpu_rdata:16'd0;
 hack_cpu cpu(.clk(sys_clk),.rst(sys_rst),.hold(1'b0),.instruction(rom[pc]),.mem_in(datain),
    .mem_out(dataout),.mem_addr(addr),.mem_write(write_enable),.pc(pc),.retire(retire),
    .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 wire stage_start,stage_put,stage_commit,stage_abort;wire [15:0] stage_data;
 wire stage_ready,put_ready,pending,reject,front_valid,front_bank;
 wire [11:0] stage_count;
 wire [10:0] hcount;wire [9:0] vcount,source_x;wire [8:0] source_y;
 wire hs,vs,de;wire [7:0] r,g,b;
 atlas_854_text_mmio regs(.clk(sys_clk),.rst(sys_rst),.cpu_select(selected),.cpu_write(write_enable),
    .cpu_addr(addr[1:0]),.cpu_wdata(dataout),.cpu_rdata(cpu_rdata),.*);
 atlas_854_text_mode #(.FONT_FILE("atlas_text8x14.hex")) text(.sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.*);
 reg [15:0] expected_a[0:3603],expected_b[0:3603];
 integer starts=0,commits=0,puts=0,checks=0,writes=0,retired=0,pixels=0,fh;
 task ck(input logic yes,input string why);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h addr=%h starts=%0d puts=%0d",why,pc,addr,starts,puts);end endtask
 always @(posedge sys_clk)if(!sys_rst)begin
    if(retire)retired=retired+1;
    if(write_enable)begin
       writes=writes+1;
       ck((addr>=10000&&addr<=13618)||selected,"native write restricted to shadow/scratch or text MMIO");
       if(addr<16384)ram[addr]<=dataout;
    end
    if(stage_start)begin ck(stage_ready&&starts==commits,"real CPU stage start");starts=starts+1;end
    if(stage_put)begin ck(put_ready&&puts<3604,"real CPU staged valid cell");
       ck(stage_data===(starts==1?expected_a[puts]:expected_b[puts]),"native terminal cell data matches independent oracle");puts=puts+1;end
    if(stage_commit)begin ck(puts==3604&&stage_count==3604,"real CPU only commits full grid");commits=commits+1;puts=0;end
    ck(!stage_abort&&!reject,"native driver no accidental rejection/abort");
 end
 always @(posedge pixel_clk)begin
   #0.001;
   if(!pixel_rst&&front_valid&&!front_bank&&de&&pixels<921600)begin
      $fwrite(fh,"%c%c%c",r,g,b);pixels=pixels+1;
   end
 end
 initial begin
   $readmemh("native-text.hex",rom);$readmemh("expected-a.hex",expected_a);$readmemh("expected-b.hex",expected_b);
   for(integer j=0;j<16384;j=j+1)ram[j]=16'hf00d;
   fh=$fopen("native-frame.ppm","wb");ck(fh!=0,"image output");$fwrite(fh,"P6\n1280 720\n255\n");
   repeat(6)@(posedge sys_clk);@(negedge sys_clk);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
   wait(ram[13618]==16'd12345);#1;ck(ram[13616]==1,"busy flush returned without write");ck(ram[13617]==0,"final flush returned success");
   ck(starts==2&&commits==2&&puts==0,"two genuine full publishes");
   for(integer j=0;j<3604;j=j+1)ck(ram[10000+j]===expected_b[j],"final native shadow word exact");
   ck(ram[9999]==16'hf00d&&ram[13619]==16'hf00d,"native RAM bounds intact");
   wait(front_valid&&!front_bank);wait(pixels==921600);$fclose(fh);
   $display("PASS real native text console %0d checks, %0d retired instructions, %0d CPU writes, two complete shadow/published grids, %0d captured pixels",checks,retired,writes,pixels);$finish;
 end
 initial begin #90000000;$fatal(1,"native text console timeout");end
endmodule

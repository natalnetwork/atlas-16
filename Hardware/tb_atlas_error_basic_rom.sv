// ERR1 real synchronous CPU + actual four-page instruction loader.
`timescale 1ns/1ps
module tb_atlas_error_basic_rom;
 logic clk=0,rst=1,cpu_rst=1,host_hold=1;
 logic [4:0] cmd=0;
 logic [15:0] load_addr=0,load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [15:0] written,verified,selector,inst,addr,alu;
 wire [2:0] published;
 wire [1:0] selected;
 wire [14:0] pc;
 wire valid,ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
 logic [15:0] image[0:57343],ram[0:32767],want[0:40];
 integer checks=0,clocks=0,retires=0,reads=0,writes=0,irq_count=0,irq_returns=0;
 integer f,i,j,irq_goal,trigger,first_pc,stop_pc,timer_pc,steps,n,status,line,expected_retires,x;
 reg [1023:0] romfile,fixture;
 logic running=0;
 wire irq_req=running&&irq_count<irq_goal&&!irq_context&&retires>=trigger;
 wire irq_return=we&&addr==16'h6475&&alu==1;
 atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),
   .load_cmd(cmd),.load_pages(3'd4),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),
   .cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),
   .verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),
   .selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),
   .selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),
   .irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),
   .instruction(inst),.mem_in(ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(we),
   .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),
   .irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),
   .irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d",msg,i,pc);
 endtask
 task tick;#1;clk=1;#1;clk=0;#1;endtask
 task command(input [4:0] c,input [15:0] a,d);
   cmd=c;load_addr=a;load_data=d;tick;
 endtask
 always @(posedge clk)if(running)begin
   clocks++;
   if(retire)begin
     retires++;if(ri)reads++;
     ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact linked instruction");
     ck(!ri||addr<24576,"no external data read");
   end
   if(irq_accept)irq_count++;
   if(irq_return_commit)irq_returns++;
   if(we)begin
     writes++;
     ck(addr==188||addr==159||(addr>=192&&addr<=232)||(addr>=4674&&addr<=4702)
        ||(irq_context&&(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475)),"only scratch/queue and actual timer");
     ram[addr]<=alu;
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)
       ||!$value$plusargs("entry=%d",first_pc)||!$value$plusargs("stop=%d",stop_pc)
       ||!$value$plusargs("timer=%d",timer_pc))$fatal(1,"args");
   $readmemh(romfile,image);tick;rst=0;command(1,0,0);
   for(j=0;j<57344;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loader write");end
   for(j=0;j<57344;j++)begin command(4,j,image[j]);ck(pending_verify,"verify request");command(0,0,0);ck(verified==j+1&&!ready,"verify reply");end
   command(8,0,0);ck(ready&&blocked&&published==4,"published");
   cmd=0;host_hold=0;f=$fopen(fixture,"r");
   if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
   for(i=0;i<n;i++)begin
     cpu_rst=1;tick;cpu_rst=0;
     if($fscanf(f,"%d %d %d %d",status,line,irq_goal,expected_retires)!=4)$fatal(1,"input");
     for(j=0;j<41;j++)begin if($fscanf(f,"%d",x)!=1)$fatal(1,"queue");want[j]=16'(x);end
     for(j=0;j<32768;j++)ram[j]=16'ha55a;
     ram[4482]=16'(status);ram[4485]=16'(line);ram[21]=16'hffff;ram[22]=9;
     clocks=0;retires=0;reads=0;writes=0;irq_count=0;irq_returns=0;trigger=40;
     store.bank=1;cpu.reg_pc=first_pc[14:0];cpu.reg_d=16'h9abc;cpu.reg_a=0;cpu.execute_phase=0;
     running=1;steps=0;
     while(pc!==stop_pc[14:0]&&steps<5000)begin tick;steps++;end
     running=0;
     ck(pc===stop_pc[14:0]&&steps<5000&&!load_fault&&!sel_fault&&!irq_fault,"bounded exact return");
     ck(selected==1&&irq_count==irq_goal&&irq_returns==irq_goal&&!irq_context,"selector and IRQ exact");
     ck(ram[188]==74&&ram[4482]==16'(status)&&ram[4485]==16'(line),"unchanged raw result");
     ck(ram[191]==16'ha55a&&ram[233]==16'ha55a,"queue neighbors");
     ck(!irq_goal||ram[21]==0&&ram[22]==10,"real timer carry");
     for(j=0;j<41;j++)ck(ram[192+j]===want[j],"exact queue bytes and untouched tail");
     if(!irq_goal)ck(retires==expected_retires,"same actual native functional retire count");
     $display("ERR %0d %0d %0d %0d %0d %0d %0d",status,line,irq_goal,clocks,retires,reads,writes);
   end
   $display("PASS ERR1 actual native formatter cases=%0d checks=%0d",n,checks);$finish;
 end
endmodule

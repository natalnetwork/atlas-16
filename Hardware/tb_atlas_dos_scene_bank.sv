// Actual synchronous CPU + IR2 store: exact old desktop staging write trace.
`timescale 1ns/1ps
module tb_atlas_dos_scene_bank #(parameter integer WRITES=2483);
 localparam N=90112, AW=$clog2(N+1), BUSY=3526, SAVEP=3524, SAVED=3523, EVENT=3525;
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
 logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
 wire [15:0] selector,inst,addr,alu;wire [14:0] pc;
 wire valid,ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
 reg [15:0] image[0:N-1],ram[0:32767];reg [31:0] expected[0:WRITES-1];
 reg [1023:0] romfile,tracefile,fixture;
 integer entry,target,deny,trap,timer_pc,pageentry,returnwrite,gate,returnpc,caller;
 integer n,i,j,f,sel,irq,kind,checks=0,clocks=0,retires=0,sw=0,irq_count=0,irq_ret=0,steps,stagewrites=0;
 logic injected=0;
 wire irq_req=running&&irq!=0&&irq_count==0&&selected==7&&pc>=24576&&stagewrites>=1;
 wire irq_return=we&&addr==16'h6475&&alu==1;
 wire [15:0] local_data=addr==16'h64a0 ? ((running&&kind==21&&sw==2)?(selector^16'h1):selector):ram[addr];
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),.instruction(inst),.mem_in(local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 task ck(input logic ok,input string what);checks++;if(ok!==1'b1)$fatal(1,"%s row=%0d kind=%0d PC=%0d sel=%0d",what,i,kind,pc,selected);endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
 always @(posedge clk) if(running)begin
  clocks++;
  if(retire)begin retires++;ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact fetched word");if(pc>=24576)ck(selected==7&&ram[BUSY]==8,"exclusive page7");end
  if(irq_accept)irq_count++;if(irq_return_commit)irq_ret++;
  if(we)begin
   if(addr==16'h64a0)begin
    ck(!irq_context&&pc<24576,"foreground common selector");
    if(sw==0)ck(pc==gate+5&&alu==7&&ram[BUSY]==8,"checked entry selector PC");else ck(sw==1&&pc==returnwrite&&alu==sel&&ram[BUSY]==8,"checked return selector PC");sw++;
   end else begin
    if(irq_context)ck(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475,"IRQ writes only timer");
    else if(addr>=4096&&addr<6144)begin ck(selected==7&&ram[BUSY]==8&&(kind==0||(kind>=16&&kind<=21)),"stage exclusive");ck(stagewrites<WRITES&&{addr,alu}===expected[stagewrites],"exact ordered old scene write");stagewrites++;end
    else ck(addr==14097||addr==SAVEP||addr==BUSY||addr==9998||addr==SAVED||addr==EVENT,"no unrelated store");ram[addr]<=alu;
   end
  end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("trace=%s",tracefile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry)||!$value$plusargs("target=%d",target)||!$value$plusargs("deny=%d",deny)||!$value$plusargs("trap=%d",trap)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("pageentry=%d",pageentry)||!$value$plusargs("returnwrite=%d",returnwrite)||!$value$plusargs("gate=%d",gate)||!$value$plusargs("returnpc=%d",returnpc)||!$value$plusargs("caller=%d",caller))$fatal(1,"args");
  $readmemh(romfile,image);$readmemh(tracefile,expected);tick;rst=0;command(1,0,0);
  for(j=0;j<N;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
  for(j=0;j<N;j++)begin command(4,j,image[j]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==j+1&&!pending_verify&&!ready,"verified");end
  command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"exact publication");cmd=0;host_hold=0;
  f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
  for(i=0;i<n;i++)begin
   if($fscanf(f,"%d %d %d",sel,irq,kind)!=3)$fatal(1,"row");
   cpu_rst=1;tick;cpu_rst=0;
   for(j=0;j<32768;j++)ram[j]=0;for(j=4096;j<6144;j++)ram[j]=16'h83de^(j*41);
   ram[14048]=caller;ram[21]=16'hffff;ram[22]=42;if(irq)begin ram[16'h6470]=1;ram[16'h6471]=4;ram[16'h647a]=timer_pc;end
   case(kind)
    1:begin ram[BUSY]=1;ram[SAVEP]=2;end 2:ram[9926]=1;3:ram[3610]=9;4:ram[3832]=1;5:ram[13747]=1;6:ram[16'h6474]=1;7:ram[16'h6470]=1;8:ram[16'h620a]=1;9:ram[3254]=6;
    10:ram[3640]=2;22:ram[3616]=1;23:ram[3545]=1;24:ram[3641]=512;
    25:ram[14048]=0;26:ram[3529]=1;27:ram[3639]=1;
    default:begin end
   endcase
   store.bank=sel;cpu.reg_pc=entry;cpu.reg_d=16'hbeef;cpu.reg_a=0;cpu.execute_phase=0;
   clocks=0;retires=0;sw=0;irq_count=0;irq_ret=0;stagewrites=0;injected=0;running=1;steps=0;
   while(pc!==target&&pc!==deny&&pc!==trap&&steps<40000&&!sel_fault&&!irq_fault)begin
    if(!injected&&selected==7&&pc==pageentry&&kind>=11&&kind<=15)begin
      case(kind)
        11:ram[SAVEP]=ram[SAVEP]^16'h1;
        12:ram[3640]=2;
        13:ram[EVENT]=14;
        14:ram[16'h6470]=1;
        15:ram[14048]=0;
      endcase
      injected=1;
    end
    if(!injected&&pc==returnpc&&kind>=16&&kind<=20)begin
      case(kind)
        16:ram[3640]=2;
        17:ram[SAVED]=ram[SAVED]^16'h1;
        18:ram[EVENT]=14;
        19:ram[14048]=0;
        20:ram[16'h6470]=1;
      endcase
      injected=1;
    end
    tick;steps++;
   end
   running=0;
   ck(!sel_fault&&!irq_fault&&steps<40000,"bounded path");
   if(kind==0)begin ck(pc==target&&selected==sel&&sw==2&&stagewrites==WRITES,"qualified complete stage and selector restore");ck(irq_count==irq&&irq_ret==irq&&!irq_context,"timer returned exactly");ck(ram[21]==(irq?0:16'hffff)&&ram[22]==(irq?43:42),"timer count");ck(ram[SAVEP]==0&&ram[SAVED]==0&&ram[EVENT]==0&&ram[BUSY]==0&&ram[9998]==0&&ram[14097]==4096,"scratch/reader pointer");end
   else if(kind>=11&&kind<=15)begin
    ck(pc==trap&&stagewrites==0&&sw==1,"page fault must trap before staging");
    for(j=4096;j<6144;j++)ck(ram[j]==(16'h83de^(j*41))%65536,"page fault data unchanged");
   end else if(kind>=16&&kind<=21)begin
    ck(pc==trap&&stagewrites==WRITES&&sw==(kind==21?2:1),"return fault must trap before renderer");
    ck(ram[BUSY]==8,"return fault retains ownership");
   end else begin
    ck(pc==(kind==25?trap:deny)&&stagewrites==0&&sw==0,"entry rejected before staging");
    for(j=4096;j<6144;j++)ck(ram[j]==(16'h83de^(j*41))%65536,"denied stage unchanged");
    if(kind==1)ck(ram[BUSY]==1&&ram[SAVEP]==2,"other gate untouched");
   end
   $display("SCENE_ROW %0d %0d %0d %0d %0d %0d %0d %0d",i,sel,kind,retires,clocks,stagewrites,sw,irq_ret);
  end
  $display("PASS DOS2t scene RTL %0d rows %0d checks",n,checks);$finish;
 end
endmodule

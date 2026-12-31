// Actual synchronous Hack+ CPU, IR2 instruction store and banked native config helpers.
`timescale 1ns/1ps
module tb_atlas_boot_banked;
 localparam N=90112, AW=$clog2(N+1);
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
 logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
 wire [15:0] selector,inst,addr,alu;wire [14:0] pc;
 wire valid,ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
 reg [15:0] image[0:N-1],ram[0:32767];reg [1023:0] romfile,fixture;
 integer entry,target,trap,timer_pc,begin_entry,begin_target,notice_entry,notice_target,n,i,j,f,sel,irq,len,expect_pref,expect_notice,kind,word0,checks=0,clocks=0,retires=0,irq_count=0,irq_ret=0,steps,stage_reads=0,selector_writes=0,overlay_retires=0,mode,original_kind,addr_index;
 wire irq_req=running&&irq!=0&&irq_count==0&&((irq==1&&retires>=4)||(irq==2&&selected==6&&pc>=24576)||(irq==3&&selected==6&&pc<24576));
 wire irq_return=we&&addr==16'h6475&&alu==1;
 wire [15:0] local_data=addr==16'h64a0 ? selector:ram[addr];
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault),.selector_fault(sel_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),.instruction(inst),.mem_in(local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 task ck(input logic ok,input string what);checks++;if(ok!==1'b1)$fatal(1,"%s row=%0d kind=%0d PC=%0d sel=%0d",what,i,kind,pc,selected);endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
 always @(posedge clk) if(running)begin
  clocks++;if(retire)begin retires++;
   ck((pc<24576||selected==6)&&inst===image[pc+(pc>=24576?selected*8192:0)],"exact linked ROM word");
   if(pc>=24576)overlay_retires++;
   if(ri&&addr>=4096&&addr<6144)begin ck(kind==0&&mode==0&&len>=14&&len<=19&&addr<4096+(len+1)/2,"within verified file extent");stage_reads++;end
  end
  if(irq_accept)irq_count++;if(irq_return_commit)irq_ret++;
  if(we)begin
   if(irq_context)ck(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475,"IRQ timer-only stores");
   else if(addr==16'h64a0)begin ck(kind==0||kind==9,"only admitted requests switch");ck(selector_writes==0?alu==6:alu==sel,"exact checked selector order");selector_writes++;end
   else if(addr==9998)ck(kind==0||kind==9,"only linker gate scratch");
   else if(addr>=3523&&addr<=3526)ck(kind==0||kind==4||kind==5||kind==6||kind==7||kind==9,"gate scratch only following phase validation");
   else if(mode==0)ck(kind==0&&(addr==14109||addr==14105),"only parser preference/notice stores");
   else if(mode==1)ck(kind==0&&(addr==14461||addr==9664||addr==9665||addr==157||addr==158||(addr>=165&&addr<175)),"only fixed config file setup stores");
   else ck(kind==0&&(addr==14109||addr==14105||addr==14461||addr==14462||addr==188||(addr>=192&&addr<=222)),"only fixed notice response stores");
   if(addr!=16'h64a0)ram[addr]<=alu;
  end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry)||!$value$plusargs("target=%d",target)||!$value$plusargs("trap=%d",trap)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("begin_entry=%d",begin_entry)||!$value$plusargs("begin_target=%d",begin_target)||!$value$plusargs("notice_entry=%d",notice_entry)||!$value$plusargs("notice_target=%d",notice_target))$fatal(1,"args");
  $readmemh(romfile,image);tick;rst=0;command(1,0,0);
  for(j=0;j<N;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
  for(j=0;j<N;j++)begin command(4,j,image[j]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==j+1&&!pending_verify&&!ready,"verified");end
  command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"exact publication");cmd=0;host_hold=0;
  f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
  for(i=0;i<n;i++)begin
   if($fscanf(f,"%d %d %d %d %d %d %d",sel,irq,len,expect_pref,expect_notice,kind,mode)!=7)$fatal(1,"row");
   cpu_rst=1;tick;cpu_rst=0;
   for(j=0;j<32768;j++)ram[j]=0;for(j=0;j<10;j++)begin if($fscanf(f,"%h",word0)!=1)$fatal(1,"word");ram[4096+j]=word0;end
   ram[21]=16'hffff;ram[22]=42;ram[14109]=mode==2?0:1;ram[14105]=mode==2?expect_notice:0;ram[14461]=mode==1?5:mode==2?8:kind==1?5:7;ram[44]=kind==2?9:12;ram[131]=len;ram[189]=1;
   if(kind==3)ram[3526]=4;
   if(kind==4)ram[14462]=1;
   if(kind==5)ram[16'h6474]=1;
   if(kind==6)ram[16'h6470]=1;
   if(kind==7)ram[3832]=1;
   if(kind==8)ram[3524]=1;
   if(mode==1&&kind==1)ram[14461]=7;
   if(mode==2&&kind==1)ram[14461]=7;
   if(irq)begin ram[16'h6470]=1;ram[16'h6471]=4;ram[16'h647a]=timer_pc;end
   store.bank=sel;cpu.reg_pc=mode==1?begin_entry:mode==2?notice_entry:entry;cpu.reg_d=16'hbeef;cpu.reg_a=0;cpu.execute_phase=0;
   clocks=0;retires=0;irq_count=0;irq_ret=0;stage_reads=0;overlay_retires=0;selector_writes=0;running=1;steps=0;
   while(pc!==(mode==1?begin_target:mode==2?notice_target:target)&&pc!==trap&&steps<5000&&!sel_fault&&!irq_fault)begin
    tick;steps++;
    if(kind==9&&selected==6&&selector_writes==1)ram[3526]=0;
   end
   running=0;
   ck(!sel_fault&&!irq_fault&&steps<5000,"bounded checked entry/exit");
   if(kind==0)begin
     ck(pc==(mode==1?begin_target:mode==2?notice_target:target)&&selected==sel&&selector_writes==2&&overlay_retires>0,"page6 executes and restores original selector");
     ck(ram[3523]==0&&ram[3524]==0&&ram[3525]==0&&ram[3526]==0,"exclusive scratch released");
     ck(irq_count==(irq!=0)&&irq_ret==(irq!=0)&&!irq_context,"timer returned exactly");
     if(mode==0)ck(ram[14109]==expect_pref&&ram[14105]==expect_notice,"exact parser result");
     if(mode==1)begin ck(ram[14461]==7&&ram[9664]==9&&ram[9665]==5&&ram[157]==15&&ram[158]==0,"exact setup descriptor");
       ck(ram[165]==65&&ram[166]==84&&ram[167]==76&&ram[168]==65&&ram[169]==83&&ram[170]==46&&ram[171]==67&&ram[172]==79&&ram[173]==78&&ram[174]==70,"exact ATLAS.CONF filename");end
     if(mode==2)begin ck(ram[14105]==0&&ram[14109]==0&&ram[14461]==0&&ram[14462]==0&&ram[188]==(expect_notice==1?78:79),"exact notice status");
      ck(ram[192]==10&&ram[193]==65&&ram[194]==84&&ram[195]==76&&ram[196]==65&&ram[197]==83&&ram[198]==46&&ram[199]==67&&ram[200]==79&&ram[201]==78&&ram[202]==70,"exact notice prefix");
      if(expect_notice==1)ck(ram[204]==73&&ram[205]==78&&ram[206]==86&&ram[207]==65&&ram[208]==76&&ram[209]==73&&ram[210]==68&&ram[211]==10&&ram[218]==32&&ram[219]==0,"invalid response");
      else ck(ram[204]==82&&ram[205]==69&&ram[206]==65&&ram[207]==68&&ram[208]==32&&ram[209]==69&&ram[210]==82&&ram[211]==82&&ram[212]==79&&ram[213]==82&&ram[214]==10&&ram[221]==32&&ram[222]==0,"read error response");end
   end else begin
    ck(pc==trap&&stage_reads==0,"denied before file reads");
    if(kind==9)ck(selected==6&&selector_writes==1,"post-entry trap retains page and failstops");
    else ck(selected==sel&&selector_writes==0,"denied before selector");
   end
   $display("BOOT_BANK_ROW %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",i,sel,kind,mode,retires,clocks,stage_reads,irq_ret,selector_writes,overlay_retires);
  end
  $display("PASS boot banked RTL %0d rows %0d checks",n,checks);$finish;
 end
endmodule

// ROMBANK9i: paired actual synchronous CPU and instruction-bank store.
// Test-only PC placement; full original store traces are compared.
`timescale 1ns/1ps
module tb_atlas_cold_messages;
  localparam N=90112, AW=$clog2(N+1), BUSY=3526, EVENT=3525, SAVEP=3524, SAVED=3523;
  logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
  logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
  wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
  wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
  wire [15:0] selector,inst,addr,alu;wire [14:0] pc;
  wire valid,ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
  reg [15:0] image[0:N-1],ram[0:32767];
  reg [1023:0] romfile,fixture;
  integer n,i,j,f,candidate,sel,irq,kind,msg,entry,target,timer_pc,pageentry,returnwrite,gate;
  integer missing=0, loadwords=N, checks=0,clocks=0,retires=0,sw=0,irq_count=0,irq_ret=0,steps,reads=0,writes=0;
  string trace,state;
  logic injected=0;
  logic [3:0] profile_pages=8;
  wire irq_req=running&&irq!=0&&irq_count==0&&(!candidate?retires>=2:(selected==4&&pc>=24576));
  wire irq_return=we&&addr==16'h6475&&alu==1;
  wire [15:0] local_data=addr==16'h64a0 ? selector:ram[addr];
  atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(profile_pages),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
  hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),.instruction(inst),.mem_in(local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
  task ck(input logic ok,input string what);
    checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d kind=%0d PC=%0d sel=%0d",what,i,kind,pc,selected);
  endtask
  task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
  task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
  function automatic logic output_addr(input [15:0] a);
    return a==158||a==159||a==188||(a>=193&&a<=224)||a==3615||a==9917;
  endfunction
  always @(posedge clk) if(running)begin
    clocks++;
    if(retire)begin
      retires++;if(ri)reads++;if(wi)writes++;
      ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact fetched word");
      if(pc>=24576)ck(candidate&&selected==4&&ram[BUSY]==2,"only gated page4");
    end
    if(irq_accept)irq_count++;
    if(irq_return_commit)irq_ret++;
    if(we)begin
      if(addr==16'h64a0)begin
        ck(candidate&&!irq_context&&pc<24576,"foreground common selector only");
        if(sw==0)ck(pc==gate+5&&alu==4&&ram[BUSY]==2,"exact checked entry selector PC");
        else ck(sw==1&&pc==returnwrite&&alu==sel&&ram[BUSY]==2,"exact checked return selector PC");
        sw++;
      end else begin
        if(irq_context)ck(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475,"IRQ writes timer only");
        else if(output_addr(addr))trace={trace,$sformatf("%04x=%04x,",addr,alu)};
        else ck(candidate&&((addr>=SAVED&&addr<=BUSY)||addr==9998),"no unexpected store");
        ram[addr]<=alu;
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("candidate=%d",candidate)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("pageentry=%d",pageentry)||!$value$plusargs("returnwrite=%d",returnwrite)||!$value$plusargs("gate=%d",gate))$fatal(1,"args");
    if($value$plusargs("missing=%d",missing)&&missing)begin profile_pages=4;loadwords=57344;end
    $readmemh(romfile,image);tick;rst=0;
    command(1,0,0);
    for(j=0;j<loadwords;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
    for(j=0;j<loadwords;j++)begin command(4,j,image[j]);ck(pending_verify," verify pending");command(0,0,0);ck(verified==j+1&&!pending_verify&&!ready,"verified");end
    command(8,0,0);ck(ready&&blocked&&published==profile_pages&&!load_fault,"exact publication");
    cmd=0;host_hold=0;f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
    for(i=0;i<n;i++)begin
      if($fscanf(f,"%d %d %d %d %d %d",msg,sel,irq,kind,entry,target)!=6)$fatal(1,"row");
      cpu_rst=1;tick;cpu_rst=0;
      for(j=0;j<32768;j++)ram[j]=16'h83de^(j*41);
      ram[21]=16'hffff;ram[22]=42;ram[SAVED]=0;ram[SAVEP]=0;ram[EVENT]=0;ram[BUSY]=0;ram[9926]=0;ram[3277]=0;ram[9998]=0;
      if(kind==1)begin ram[BUSY]=1;ram[SAVED]=16'hcafe;ram[EVENT]=11;ram[SAVEP]=3;end
      if(kind==2)begin ram[9926]=1;ram[SAVED]=16'hcafe;ram[EVENT]=16'hface;ram[SAVEP]=16'h7654;end
      if(kind==3)ram[EVENT]=10;
      if(kind==4)ram[SAVEP]=2;
      if(kind==8)ram[3277]=1;
      store.bank=sel;cpu.reg_pc=entry;cpu.reg_d=16'hbeef;cpu.reg_a=0;cpu.execute_phase=0;
      clocks=0;retires=0;sw=0;irq_count=0;irq_ret=0;reads=0;writes=0;trace="";state="";injected=0;
      running=1;steps=0;
      while(pc!==target&&steps<5000&&(!sel_fault||missing)&&!irq_fault)begin
        if(!injected&&selected==4&&pc==pageentry&&kind==5)begin ram[EVENT]=65535;injected=1;end
        if(!injected&&selected==4&&pc==pageentry&&kind==6)begin ram[SAVEP]=4;injected=1;end
        tick;steps++;
      end
      running=0;
      if(missing)begin ck(sel_fault&&pc==target&&sw==1&&trace==""&&selected==sel,"missing page fails stopped before message");$display("COLD DENIED 9 %0d %0d",sw,retires);end
      else begin ck(pc==target&&steps<5000&&!load_fault&&!sel_fault&&!irq_fault,"bounded target");
      if(kind!=0)begin
        ck(trace==""&&sw==(kind==5||kind==6?1:0)&&irq_count==0,"denied before message stores");
        if(kind==1||kind==2)ck(ram[SAVED]==16'hcafe&&ram[EVENT]==(kind==1?11:16'hface)&&ram[SAVEP]==(kind==1?3:16'h7654),"active scratch untouched");
        $display("COLD DENIED %0d %0d %0d",kind,sw,retires);
      end else begin
        ck(selected==sel&&irq_count==irq&&irq_ret==irq&&!irq_context,"exact caller selector and IRQ state");
        ck(ram[SAVED]==0&&ram[SAVEP]==0&&ram[EVENT]==0&&ram[BUSY]==0&&ram[9998]==0,"scratch clear");
        ck(ram[21]==(irq?0:16'hffff)&&ram[22]==(irq?43:42),"exact timer count");
        ck(cpu.reg_a==target,"exact continuation A");
        for(j=0;j<16384;j++)if(output_addr(j))state={state,$sformatf("%04x,",ram[j])};
        $display("COLD %0d %0d %0d %0d %0d %04x %0d %0d %s %s",i,clocks,retires,sw,irq_count,cpu.reg_d,reads,writes,state,trace);
      end
      end
    end
    $display("PASS actual synchronous cold shell CPU checks %0d profile %0d",checks,candidate);$finish;
  end
endmodule

`timescale 1ns/1ps
module tb_native_document_snapshot;
 logic clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] addr,dout;
 wire we,retire,ri;
 logic [15:0] rom[0:32767],ram[0:16383];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc];
 wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 int f,count,n,caret,bank,fault,nchar,ok,mode,done,copy,cycles,total=0,retired=0,case_retires=0,reads=0,writes=0,checks=0,max_good=0;
 int i,j;logic [15:0] v;
 string romfile,fixture;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 always @(posedge clk)if(!rst)begin
  if(retire)begin retired++;case_retires++;end
  if(ri&&retire)begin
   if(!((addr>=320&&addr<320+nchar&&addr<1344)||addr==256||addr==257||addr==3610||addr==3611||addr==3527||addr==3529||addr==2805||addr==2806||addr==2785||addr==2804||addr==155||(addr>=3732&&addr<=3752)))$fatal(1,"unexpected read %d at pc %d case %d",addr,pc,i);reads++;
  end
  if(we)begin
   if(!((addr>=3738&&addr<=3752)||(addr>=5500&&addr<=6011)))$fatal(1,"unexpected write %d",addr);ram[addr]<=dout;writes++;
  end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("done=%d",done)||!$value$plusargs("copy=%d",copy))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",count)!=1)$fatal;
  for(i=0;i<count;i++)begin
   if($fscanf(f,"%d %d %d %d %d %d %d",n,caret,bank,fault,nchar,ok,mode)!=7)$fatal;
   for(j=0;j<16384;j++)ram[j]=16'hdead;
   ram[256]=16'(n);ram[257]=16'(caret);ram[3610]=7;ram[3611]=7;ram[3527]=7;ram[3529]=16'(mode);ram[2805]=16'(mode);ram[2806]=16'(bank);ram[2785]=1;ram[2804]=1;ram[155]=14;
   // Fixture's trusted source version and freeze. Not an actual caller or ABI.
   ram[3732]=1;ram[3733]=16'h0019;ram[3734]=16'h0001;ram[3738]=0;
   for(j=0;j<nchar;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[320+j]=v;end
   case(fault)
    1:ram[3732]=0;2:ram[3610]=0;3:ram[3527]=8;4:ram[2806]=2;5:ram[2804]=0;6:ram[3733]=0; // high word also cleared below
    default:;
   endcase
   if(fault==6)ram[3734]=0;
   if(fault==16)begin
    ram[3738]=1;ram[3739]=9;ram[3740]=7;ram[3741]=16'h18;ram[3742]=1;ram[3743]=1;ram[3744]=0;
    for(j=0;j<512;j++)ram[5500+j]=16'h1234;
   end
   rst=1;tick;rst=0;cycles=0;case_retires=0;
   while(pc!==15'(done)&&cycles<250000)begin
    if(pc==15'(copy)&&fault>=7)begin
     if(fault==7)ram[3733]=16'h001a;
     if(fault==8)ram[3610]=8;
     if(fault==9)ram[2806]=0;
     if(fault==10)ram[3732]=0;
     if(fault==11)ram[3734]=2;
     if(fault==12)ram[2805]=2;
     if(fault==13)ram[3529]=2;
     if(fault==14)ram[256]=512;
     if(fault==15)ram[155]=13;
    end
    if(fault!=16&&ram[3738]==1&&pc!=15'(done))begin
     // Publication must never be early: exact metadata is already written.
     if(ram[3739]!==16'(n)||ram[3740]!=7||ram[3741]!=16'h19||ram[3742]!=1||ram[3743]!=16'(mode)||ram[3744]!=16'(bank))$fatal(1,"early publish %d",i);
    end
    tick;cycles++;
   end
   if(pc!==15'(done)||ram[3738]!==16'(fault==16?1:ok))$fatal(1,"case %d fault %d len %d status %h",i,fault,n,ram[3738]);
   if(ok)begin
    if(ram[3739]!==16'(n)||ram[3740]!=7||ram[3741]!=16'h19||ram[3742]!=1||ram[3743]!=16'(mode)||ram[3744]!=16'(bank))$fatal(1,"wrong meta");
    // Mutation after capture cannot change packed snapshot.
    for(j=0;j<nchar;j++)ram[320+j]=16'hffff;
    if(case_retires>max_good)max_good=case_retires;
   end else if(fault==16)begin
    if(ram[3752]!=2||ram[3739]!=9||ram[3740]!=7||ram[3741]!=16'h18||ram[3742]!=1||ram[3743]!=1||ram[3744]!=0)$fatal(1,"busy snapshot modified");
   end else for(j=3739;j<=3744;j++)if(ram[j]!=0)$fatal(1,"failed metadata exposed");
   for(j=0;j<512;j++)begin if($fscanf(f,"%h",v)!=1||ram[5500+j]!==v)$fatal(1,"case %d packed word %d got %h expected %h",i,j,ram[5500+j],v);checks++;end
   if(ram[5499]!==16'hdead||ram[6012]!==16'hdead)$fatal(1,"out of range");total+=cycles;
  end
  $display("PASS frozen document CPU RTL %d cases %d cycles, %d retires, %d reads, %d writes, %d word checks, %d maximum success retires",count,total,retired,reads,writes,checks,max_good);$finish;
 end
endmodule

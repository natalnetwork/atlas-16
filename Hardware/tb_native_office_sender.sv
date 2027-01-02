`timescale 1ns/1ps
module tb_native_office_sender;
 logic clk=0,rst=1;
 wire [14:0] pc;wire [15:0] addr,dout;wire we,retire,ri;
 logic [15:0] rom[0:32767],ram[0:16383];logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc];
 wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 integer f,stream_out,n,sz,cases,j,k,load_pc,send_pc,copy_pc,done,cycles,idx,reads,next_idx,total_reads=0;
 integer op,sid,ack,ackn,freeze,epoch,owner,version,mode,bank,drift,rcode,phase,cursor,ready,readat,readn;
 logic sending=0;logic [15:0] v;reg [1023:0] romfile,fixture,streamfile;
 function automatic integer code_index(input integer a);
   if(a>=14752&&a<16384)code_index=a-14752;
   else if(a>=2368&&a<2784)code_index=a-2368+1632;
   else code_index=-1;
 endfunction
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task run(input integer entry);begin
   ram[143]=16'(entry);rst=1;tick;rst=0;cycles=0;
   while(pc!==15'(done)&&cycles<250000)begin
     if(sending&&drift==1&&pc===15'(copy_pc))begin ram[3732]=0;drift=2;end
     tick;cycles++;
   end
   if(pc!==15'(done))$fatal(1,"timeout case=%d pc=%d",k,pc);
 end endtask
 always @(posedge clk)if(!rst)begin
   if(sending&&retire&&ri)begin
     idx=code_index(int'(addr));
     if(addr>=5570&&addr<5500+sz)idx=n+int'(addr)-5500;
     if(idx>=0)begin
       if(idx<readat||idx>=readat+readn||(idx>=n&&idx<n+70))$fatal(1,"unexpected source read case=%d idx=%d",k,idx);
       if(next_idx==n)next_idx=n+70;
       if(idx!=next_idx)$fatal(1,"nonsequential read");
       next_idx++;reads++;total_reads++;
     end else if(!(addr==143||addr==155||addr==2785||addr==2804||addr==2805||addr==2806||addr==3527||addr==3529||addr==3610||addr==3611||(addr>=3732&&addr<=3746)||(addr>=3760&&addr<=3776)))
       $fatal(1,"unrelated read %d",addr);
   end
   if(we)begin
     if(sending&&!((addr>=3738&&addr<=3746)||(addr>=3764&&addr<=3773)||addr==3776||(addr>=6012&&addr<=6267)))$fatal(1,"unrelated write %d",addr);
     if(sending&&addr==3776&&dout!=0&&(ready==0||ram[3732]==0))$fatal(1,"ready before stable gate");
     ram[addr]<=dout;
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("load_pc=%d",load_pc)||!$value$plusargs("send_pc=%d",send_pc)||!$value$plusargs("copy_pc=%d",copy_pc)||!$value$plusargs("done=%d",done))$fatal;
   stream_out=0; if($value$plusargs("stream=%s",streamfile))begin stream_out=$fopen(streamfile,"w");if(!stream_out)$fatal;end
   $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d %d %d",n,sz,cases)!=3)$fatal;
   for(j=0;j<16384;j++)ram[j]=16'hdead;
   for(j=0;j<n;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[4096+j]=v;end
   ram[20]=2;ram[44]=12;ram[131]=16'(2*n);ram[2784]=16'(done);run(load_pc);
   if(ram[2785]!==1)$fatal(1,"loader");
   for(j=0;j<2048;j++)ram[4096+j]=16'hdead;
   for(j=0;j<512;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[5500+j]=(j<70||j>=sz)?16'hbaad:v;end
   for(j=3738;j<=3746;j++)ram[j]=0;for(j=3764;j<=3776;j++)ram[j]=0;for(j=6012;j<=6267;j++)ram[j]=0;
   ram[155]=14;ram[2804]=1;sending=1;
   for(k=0;k<cases;k++)begin
     if($fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",op,sid,ack,ackn,freeze,epoch,owner,version,mode,bank,drift,rcode,phase,cursor,ready,readat,readn)!=17)$fatal;
     ram[3760]=16'(op);ram[3761]=16'(sid);ram[3762]=16'(ack);ram[3763]=16'(ackn);ram[3774]=16'(epoch);
     ram[3732]=16'(freeze);ram[3733]=16'(version);ram[3734]=0;
     ram[3610]=16'(owner);ram[3611]=16'(owner);ram[3527]=16'(owner);ram[2805]=16'(mode);ram[3529]=16'(mode);ram[2806]=16'(bank);
     reads=0;next_idx=(readat>=n&&readat<n+70)?n+70:readat;run(send_pc);
     if(ram[3764]!==16'(rcode)||ram[3765]!==16'(phase)||ram[3767]!==16'(cursor)||ram[3776]!==16'(ready))
         $fatal(1,"sender metadata case=%d op=%d got %h %h %h %h expected %d %d %d %d",k,op,ram[3764],ram[3765],ram[3767],ram[3776],rcode,phase,cursor,ready);
     if(drift==1)$fatal(1,"missed injected drift");
     for(j=0;j<256;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;if(ram[6012+j]!==v)$fatal(1,"sender payload case=%d word=%d",k,j);end
     idx=0;for(j=readat;j<readat+readn;j++)if(j<n||j>=n+70)idx++;
     if(reads!=idx)$fatal(1,"sender read count case=%d got=%d want=%d",k,reads,idx);
     // Output is a private test artifact from actual CPU-written staging.
     if(stream_out&&sid==1&&op==2&&rcode==0)begin
       $fwrite(stream_out,"%04h %04h",ram[3767],ram[3776]);
       for(j=0;j<ready;j++)$fwrite(stream_out," %04h",ram[6012+j]);
       $fdisplay(stream_out,"");
     end
   end
   if(stream_out)$fclose(stream_out);
   $display("PASS %d native sender operations, %d bounded reads",cases,total_reads);$finish;
 end
endmodule

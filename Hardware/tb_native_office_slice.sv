`timescale 1ns/1ps
module tb_native_office_slice;
 logic clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] addr,dout;
 wire we,retire,ri;
 logic [15:0] rom[0:32767],ram[0:16383];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc];
 wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 integer f,n,sz,cases,j,k,off,count,load_pc,slice_pc,done,cycles,idx,reads,next_idx,total_reads=0;
 logic slice=0; logic [15:0] v;
 reg [1023:0] romfile,fixture;
 function automatic integer code_index(input integer a);
   if(a>=14752&&a<16384)code_index=a-14752;
   else if(a>=2368&&a<2784)code_index=a-2368+1632;
   else code_index=-1;
 endfunction
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task run(input integer entry);begin
   ram[143]=16'(entry);rst=1;tick;rst=0;cycles=0;
   while(pc!==15'(done)&&cycles<250000)begin tick;cycles++;end
   if(pc!==15'(done))$fatal(1,"timeout case=%d pc=%d",k,pc);
 end endtask
 always @(posedge clk)if(!rst)begin
   if(slice&&retire&&ri)begin
     idx=code_index(int'(addr));
     if(addr>=5570&&addr<5500+sz)idx=n+int'(addr)-5500;
     if(idx>=0)begin
       if(idx<off||idx>=off+count||(idx>=n&&idx<n+70))$fatal(1,"out of slice read %d",idx);
       if(next_idx==n)next_idx=n+70;
       if(idx!=next_idx)$fatal(1,"slice nonsequential source read %d != %d",idx,next_idx);
       next_idx++;reads++;total_reads++;
     end else if(!(addr==143||addr==2785||(addr>=3738&&addr<=3746)))
       $fatal(1,"slice unrelated read %d",addr);
   end
   if(we)begin
     if(slice&&!((addr>=3738&&addr<=3746)||(addr>=6012&&addr<=6267)))$fatal(1,"slice unrelated write %d",addr);
     ram[addr]<=dout;
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("load_pc=%d",load_pc)||!$value$plusargs("slice_pc=%d",slice_pc)||!$value$plusargs("done=%d",done))$fatal;
   $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d %d %d",n,sz,cases)!=3)$fatal;
   for(j=0;j<16384;j++)ram[j]=16'hdead;
   for(j=0;j<n;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[4096+j]=v;end
   ram[20]=2;ram[44]=12;ram[131]=16'(2*n);ram[2784]=16'(done);run(load_pc);
   if(ram[2785]!==1)$fatal(1,"loader");
   for(j=0;j<2048;j++)ram[4096+j]=16'hdead;
   for(j=0;j<512;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[5500+j]=(j<70||j>=sz)?16'hbaad:v;end
   slice=1;
   for(k=0;k<cases;k++)begin
     if($fscanf(f,"%d %d",off,count)!=2)$fatal;
     for(j=0;j<256;j++)ram[6012+j]=16'hcafe;
     ram[3738]=0;ram[3739]=16'(off);reads=0;next_idx=(off>=n&&off<n+70)?n+70:off;run(slice_pc);
     if(ram[3738]!==16'(count!=0)||ram[3740]!==16'(count))$fatal(1,"slice status off=%d len=%h",off,ram[3740]);
     for(j=0;j<256;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;if(ram[6012+j]!==v)$fatal(1,"slice data off=%d index=%d expected=%h actual=%h",off,j,v,ram[6012+j]);end
     idx=0;for(j=off;j<off+count;j++)if(j<n||j>=n+70)idx++;
     if(reads!=idx)$fatal(1,"slice read count %d != %d",reads,idx);
   end
   // The isolated slice cannot overwrite outstanding staging or read revoked code.
   off=0;count=0;reads=0;ram[3738]=1;ram[3740]=13;ram[3739]=0;
   for(j=0;j<256;j++)ram[6012+j]=16'h5a5a;
   run(slice_pc);
   if(reads!=0||ram[3738]!==1||ram[3740]!==13)$fatal(1,"busy slice changed");
   for(j=0;j<256;j++)if(ram[6012+j]!==16'h5a5a)$fatal(1,"busy slice payload overwritten");
   ram[3738]=0;ram[2785]=0;run(slice_pc);
   if(reads!=0||ram[3738]!==0||ram[3740]!==0)$fatal(1,"revoked loader accepted");
   for(j=0;j<256;j++)if(ram[6012+j]!==0)$fatal(1,"revoked loader not scrubbed");
   $display("PASS %d native slices, %d bounded reads",cases,total_reads);$finish;
 end
endmodule

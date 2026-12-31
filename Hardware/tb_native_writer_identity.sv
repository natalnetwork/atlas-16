`timescale 1ns/1ps
module tb_native_writer_identity;
 logic clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] addr,dout;
 wire we,retire,ri;
 logic [15:0] rom[0:32767],ram[0:16383];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc];
 wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 int f,images,n,cases,i,j,k,offset,mask,expected,load_pc,proof_pc,done,cycles,check_count=0,retired=0,proof_retires=0,good_retires=0;
 int total=0,read_count[0:1479],expected_reads[0:1479],proof_reads=0;
 logic proof=0;logic [15:0] v,before_word;
 reg [1023:0] romfile,fixture;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task run(input integer entry);begin
   ram[143]=entry;rst=1;tick;rst=0;cycles=0;proof_retires=0;
   while(pc!==done&&cycles<250000)begin tick;cycles++;end
   if(pc!==done)$fatal(1,"proof timeout image=%d case=%d pc=%d",i,k,pc);
   total+=cycles;
 end endtask
 always @(posedge clk)if(!rst)begin
   if(retire)begin retired++;if(proof)proof_retires++;end
   if(proof&&retire&&ri)begin
     if(addr>=14752&&addr<16232)begin read_count[addr-14752]++;proof_reads++;end
     else if(addr!=143&&addr!=2785)$fatal(1,"unexpected identity read %d",addr);
   end
   if(we)begin
     if(proof)$fatal(1,"identity proof wrote memory %d",addr);
     if(!((addr>=2785&&addr<=2793)||(addr>=14752&&addr<16384)||(addr>=2368&&addr<2784)))$fatal(1,"unexpected loader write %d",addr);
     ram[addr]<=dout;
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("load_pc=%d",load_pc)||!$value$plusargs("proof_pc=%d",proof_pc)||!$value$plusargs("done=%d",done))$fatal;
   $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",images)!=1)$fatal;
   for(j=0;j<1480;j++)if($fscanf(f,"%d",expected_reads[j])!=1)$fatal;
   for(i=0;i<images;i++)begin
     proof=0;for(j=0;j<16384;j++)ram[j]=16'hdead;
     if($fscanf(f,"%d %d",n,cases)!=2||n<12||n>1632)$fatal;
     for(j=0;j<n;j++)begin if($fscanf(f,"%h",v)!=1)$fatal;ram[4096+j]=v;end
     ram[20]=2;ram[44]=12;ram[131]=2*n;ram[2784]=done;run(load_pc);
     if(ram[2785]!==1)$fatal(1,"actual loader rejected valid image %d",i);
     for(j=0;j<n;j++)if(ram[14752+j]!==ram[4096+j])$fatal(1,"loader copy %d %d",i,j);
     proof=1;
     for(k=0;k<cases;k++)begin
       if($fscanf(f,"%d %h %d",offset,mask,expected)!=3)$fatal;
       if(offset>=0)begin before_word=ram[14752+offset];ram[14752+offset]=before_word^mask;end
       else if(offset==-2)ram[2785]=0;
       for(j=0;j<1480;j++)read_count[j]=0;
       run(proof_pc);
       if(dut.reg_d!==expected)$fatal(1,"identity accepted wrong code or rejected genuine image=%d case=%d word=%d actual=%h expected=%d",i,k,offset,dut.reg_d,expected);
       if(expected==1)begin
         for(j=0;j<1480;j++)if(read_count[j]!==expected_reads[j])$fatal(1,"identity read coverage word=%d",j);
         good_retires=proof_retires;
       end
       if(offset>=0)ram[14752+offset]=before_word;else if(offset==-2)ram[2785]=1;
       check_count++;
     end
   end
   $fclose(f);$display("PASS native exact Writer identity %d actual loader images, %d identity cases, %d clocks, %d retires, %d bounded code reads, %d success retires",images,check_count,total,retired,proof_reads,good_retires);$finish;
 end
endmodule

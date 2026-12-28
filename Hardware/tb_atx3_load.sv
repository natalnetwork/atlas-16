// Real CPU RTL executes isolated native ATX3 loader, guarded behavioral RAM.
// No board, storage or timing claim.
`timescale 1ns/1ps
module tb_atx3_load;
  reg clk=0,rst=1;
  wire [14:0] pc;
  wire [15:0] addr,dout;
  wire we;
  reg [15:0] rom[0:32767],ram[0:16383];
  wire [15:0] insn=rom[pc];
  wire [15:0] din=addr<16384 ? ram[addr] : 16'hxxxx;
  hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
    .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
  integer f,count,i,j,rc,s,n,words,expected,bound,dest_limit,ret,cycles,total;
  reg [1023:0] romfile,fixture;
  reg [15:0] wordval;
  task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
  always @(posedge clk) if(!rst) begin
    if(insn[15] && insn[12] && !(addr==44 || addr==131 || (addr>=9000 && addr<9010) || (addr>=4096 && addr<bound)))
      $fatal(1,"invalid native loader read case %0d addr %h pc %h",i,addr,pc);
    if(we) begin
      if(!((addr>=9001 && addr<9010) || (addr>=6144 && addr<dest_limit)))
        $fatal(1,"invalid native loader write case %0d addr %h pc %h",i,addr,pc);
      ram[addr]<=dout;
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile) || !$value$plusargs("fixture=%s",fixture) ||
       !$value$plusargs("return_pc=%d",ret)) $fatal(1,"missing fixture arguments");
    $readmemh(romfile,rom);
    f=$fopen(fixture,"r");
    if(!f || $fscanf(f,"%d",count)!=1) $fatal(1,"bad fixture");
    for(j=0;j<16384;j=j+1) ram[j]=16'h5a5a;
    total=0;
    for(i=0;i<count;i=i+1) begin
      rc=$fscanf(f,"%d %d %d %d",s,n,words,expected);
      if(rc!=4 || words<0 || words>2048) $fatal(1,"bad header");
      ram[44]=s; ram[131]=n; ram[9000]=ret;
      bound=4096+((n/2<words)?n/2:words);
      dest_limit=6144+((expected==1)?words:0);
      for(j=0;j<words;j=j+1) begin
        if($fscanf(f,"%h",wordval)!=1) $fatal(1,"bad word");
        ram[4096+j]=wordval;
      end
      rst=1; pulse; rst=0;
      cycles=0;
      while(pc!==ret && cycles<150005) begin pulse; cycles=cycles+1;end
      if(pc!==ret || ram[9001]!==expected) $fatal(1,"result mismatch case %0d status %0d exp %0d pc %h",i,ram[9001],expected,pc);
      if(expected==1)
        for(j=0;j<words;j=j+1) if(ram[6144+j]!==ram[4096+j]) $fatal(1,"copy mismatch case %0d word %0d",i,j);
      total=total+cycles;
    end
    $fclose(f);
    $display("PASS ATX3 loader real CPU RTL %0d cases, %0d retired instructions incl trampoline",count,total);
    $finish;
  end
endmodule

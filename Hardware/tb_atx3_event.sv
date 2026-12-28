// Native ATX3 isolated loader + event core on actual Hack CPU RTL.
// Behavioral RAM fixture. Each event checks committed state and guards all
// memory accesses. No peripheral access or combined system claim.
`timescale 1ns/1ps
module tb_atx3_event;
  reg clk=0,rst=1,loading=1;
  wire [14:0] pc;
  wire [15:0] addr,dout;
  wire we;
  reg [15:0] rom[0:32767],ram[0:16383];
  wire [15:0] insn=rom[pc];
  wire [15:0] din=addr<16384 ? ram[addr] : 16'hxxxx;
  hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
    .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
  integer f,apps,i,j,k,l,rc,n,mem,nevents,kind,mode,val,want,committed,bank;
  integer load_pc,event_pc,ret,bound,work_base,active_base,total,cycles,event_count;
  reg [1023:0] romfile,fixture;
  reg [15:0] wordval;
  task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
  task run;
    begin
      rst=1; pulse; rst=0;
      cycles=0;
      while(pc!==ret && cycles<2500005) begin pulse;cycles=cycles+1;end
      if(pc!==ret) $fatal(1,"native event timeout app %0d event %0d",i,k);
      total=total+cycles;
    end
  endtask
  always @(posedge clk) if(!rst) begin
    if(insn[15] && insn[12] && !(
      addr==143 || (loading && (addr==44 || addr==131 || (addr>=4096 && addr<4096+n))) ||
      (addr>=9000 && addr<9010) ||
      (!loading && ((addr>=6144 && addr<6144+n) || (addr>=9100 && addr<9150) ||
        (addr>=9200 && addr<9264) || (addr>=10000 && addr<10064+mem) ||
        (addr>=12112 && addr<12176+mem)))))
      $fatal(1,"invalid native event read app %0d event %0d addr %h pc %h",i,k,addr,pc);
    if(we) begin
      if(!((loading && ((addr>=9001 && addr<9010)||(addr>=6144 && addr<6144+n))) ||
        (!loading && ((addr>=9104 && addr<9150)||(addr>=9200 && addr<9264) ||
          (addr>=work_base && addr<work_base+64+mem)))))
        $fatal(1,"invalid native event write app %0d event %0d addr %h pc %h",i,k,addr,pc);
      ram[addr]<=dout;
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile) || !$value$plusargs("fixture=%s",fixture) ||
       !$value$plusargs("return_pc=%d",ret) || !$value$plusargs("load_pc=%d",load_pc) ||
       !$value$plusargs("event_pc=%d",event_pc)) $fatal(1,"missing fixture arguments");
    $readmemh(romfile,rom);
    f=$fopen(fixture,"r");
    if(!f || $fscanf(f,"%d",apps)!=1) $fatal(1,"bad fixture");
    total=0;event_count=0;
    for(i=0;i<apps;i=i+1) begin
      for(j=0;j<16384;j=j+1) ram[j]=16'hdead;
      if($fscanf(f,"%d %d %d",n,mem,nevents)!=3 || n<12 || n>2048 || mem<1 || mem>2048) $fatal(1,"bad header");
      for(j=0;j<n;j=j+1) begin
        if($fscanf(f,"%h",wordval)!=1) $fatal(1,"bad word");
        ram[4096+j]=wordval;
      end
      loading=1;ram[44]=12;ram[131]=2*n;ram[9000]=ret;ram[143]=load_pc;run;
      if(ram[9001]!==1) $fatal(1,"loader failed app %0d",i);
      for(j=0;j<n;j=j+1) if(ram[6144+j]!==ram[4096+j]) $fatal(1,"load copy mismatch");
      for(j=4096;j<6144;j=j+1) ram[j]=16'hdead;
      loading=0;ram[9105]=0;ram[9106]=0;ram[143]=event_pc;
      for(k=0;k<nevents;k=k+1) begin
        if($fscanf(f,"%d %d %d %d %d %d",kind,mode,val,want,committed,bank)!=6) $fatal(1,"bad event");
        ram[9100]=ret;ram[9101]=kind;ram[9102]=mode;ram[9103]=val;
        work_base=ram[9106]==0?12112:10000;
        run;
        if(ram[9104]!==want || ram[9105]!==committed || ram[9106]!==bank)
          $fatal(1,"event status/mode/bank mismatch app %0d event %0d actual %0d %0d %0d expected %0d %0d %0d",i,k,ram[9104],ram[9105],ram[9106],want,committed,bank);
        active_base=bank==0?10000:12112;
        for(l=0;l<64+mem;l=l+1)
          if($fscanf(f,"%h",wordval)!=1 || ram[active_base+l]!==wordval)
            $fatal(1,"event state mismatch app %0d event %0d word %0d",i,k,l);
        event_count=event_count+1;
      end
    end
    $fclose(f);
    $display("PASS ATX3 event real CPU RTL %0d images %0d events, %0d retired instructions incl loads/trampolines",apps,event_count,total);
    $finish;
  end
endmodule

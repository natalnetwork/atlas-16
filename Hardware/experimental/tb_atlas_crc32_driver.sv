`timescale 1ns/1ps
// Actual synchronous CPU optional CRC ROM candidate and isolated endpoint.
// MODE 0 absent, 1 valid, 2 stuck busy, 3 wrong count, 4 start fault, 5 result status fault.
module tb_atlas_crc32_driver;
 parameter integer MODE=1;
 reg clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] addr,dataout;
 wire we,rd,wr,retire;
 reg [15:0] rom[0:32767],ram[0:16383],insn;
 wire selected=addr>=16'h6600&&addr<=16'h6607;
 wire [15:0] dev_rdata;
 integer cap_reads,ctrl0,ctrl1,pushes,result_reads,status_reads,sw_entries,retirements;
 // Faults deliberately visible to software, not silent corruption.
 wire [15:0] injected=addr==16'h6602&&MODE==2&&pushes==1?16'h0102:
     addr==16'h6602&&MODE==3&&pushes==1?16'h0201:
     addr==16'h6602&&MODE==4&&ctrl1==1?16'h0008:
     addr==16'h6602&&MODE==5&&result_reads==2&&ctrl0==1?16'h0008:dev_rdata;
 wire [15:0] din=addr<16384?ram[addr]:selected?injected:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1)) cpu(.clk(clk),.rst(rst),.hold(1'b0),
    .instruction(insn),.mem_in(din),.mem_out(dataout),.mem_addr(addr),.mem_write(we),
    .mem_read_intent(rd),.mem_write_intent(wr),.retire(retire),.irq_mode(1'b0),
    .irq_valid(1'b0),.irq_vector(15'b0),.irq_return_request(1'b0),.pc(pc));
 atlas_crc32_mmio mmio(.clk(clk),.rst(rst),.enable(MODE!=0),.select(selected),
    .write(we&&selected),.offset(addr[2:0]),.wdata(dataout),.rdata(dev_rdata));
 integer sw_pc;
 reg [15:0] data[0:18];
 always @(posedge clk)begin
    insn<=rom[pc];
    if(!rst&&retire)begin
      retirements=retirements+1;if(pc==sw_pc)sw_entries=sw_entries+1;
      if((rd||wr)&&!(selected||addr>=280&&addr<=299||addr>=450&&addr<=468))$fatal(1,"bad access %h",addr);
      if(we&&!selected)begin if(addr<280||addr>298)$fatal(1,"bad scratch");ram[addr]<=dataout;end
      if(selected)begin
        if(rd&&!wr)case(addr[2:0])
          0:cap_reads=cap_reads+1;
          2:status_reads=status_reads+1;
          4,5:result_reads=result_reads+1;
          default:$fatal(1,"unexpected read");
        endcase
        else if(we&&!rd)case(addr[2:0])
          1:begin if(dataout==0)ctrl0=ctrl0+1;else if(dataout==1)ctrl1=ctrl1+1;else $fatal(1,"control");end
          3:begin if(pushes>=19||dataout!==data[pushes])$fatal(1,"word order");pushes=pushes+1;end
          default:$fatal(1,"unexpected write");
        endcase
        else if(rd||wr)$fatal(1,"RMW not permitted");
      end
    end
 end
 integer f,n,i,j,c,stop_pc,word_count;
 reg [31:0] expected;
 reg [1023:0] fixture,romfile;
 task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
 initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
       !$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("software=%d",sw_pc)||
       !$value$plusargs("words=%d",word_count))$fatal(1,"args");
    $readmemh(romfile,rom,0,word_count-1);f=$fopen(fixture,"r");
    if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
    for(i=0;i<n;i=i+1)begin
      for(j=280;j<299;j=j+1)ram[j]=16'hdead;
      ram[299]=stop_pc;ram[279]=16'hcafe;ram[300]=16'hbabe;
      for(j=0;j<19;j=j+1)begin if($fscanf(f,"%h",data[j])!=1)$fatal(1,"input");ram[450+j]=data[j];end
      if($fscanf(f,"%h",expected)!=1)$fatal(1,"expected");
      rst=1;pulse;rst=0;c=0;cap_reads=0;ctrl0=0;ctrl1=0;pushes=0;result_reads=0;status_reads=0;sw_entries=0;retirements=0;
      while(pc!==stop_pc&&c<100000)begin pulse;c=c+1;end
      if(pc!==stop_pc||{ram[281],ram[282]}!==expected)$fatal(1,"CRC mismatch/timeout");
      if(cap_reads!==1)$fatal(1,"capability count");
      if(MODE==0)begin if(ctrl0||ctrl1||pushes||result_reads||status_reads||sw_entries!=1)$fatal(1,"absent fallback");end
      else if(MODE==1)begin if(ctrl0!=2||ctrl1!=1||pushes!=19||result_reads!=2||sw_entries!=0)$fatal(1,"hardware path absent");end
      else begin
        if(ctrl0!=2||ctrl1!=1||sw_entries!=1)$fatal(1,"fault fallback");
        if(MODE==2&&(pushes!=1||status_reads<33||status_reads>40||result_reads))$fatal(1,"bounded busy");
        if(MODE==3&&(pushes!=1||result_reads))$fatal(1,"bad count");
        if(MODE==4&&(pushes||result_reads))$fatal(1,"start fault");
        if(MODE==5&&(pushes!=19||result_reads!=2))$fatal(1,"result status fault");
      end
      if(ram[279]!==16'hcafe||ram[300]!==16'hbabe||ram[299]!==stop_pc||c!=2*retirements)$fatal(1,"guard/accounting");
      for(j=0;j<19;j=j+1)if(ram[450+j]!==data[j])$fatal(1,"input mutated");
      $display("RESULT %0d %0d %0d %0d %0d",i,c,retirements,status_reads,sw_entries);
    end
    $display("PASS optional driver mode %0d cases %0d",MODE,n);$finish;
 end
endmodule

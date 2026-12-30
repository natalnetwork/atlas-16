// AES1a: actual synchronous-ROM Hack+ CPU, isolated local RAM fixture.
`timescale 1ns/1ps
module tb_atlas_modal_alert;
  logic clk=0,rst=1;
  wire [14:0] pc;
  wire [15:0] inst,addr,data;
  wire ri,wi,retire,we,valid;
  reg [15:0] ram[0:16383],ram_data=0,request[0:88],want[0:4],stage[0:363];
  integer f,seqs,seq,call,gen,n,j,return_pc,cycles,total=0,total_calls=0,retired=0,checks=0,frame_writes=0,open_wanted=0,max_open=0,max_other=0;
  reg [1023:0] romfile,fixture;
  hack_rom rom (.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
  hack_cpu #(.SYNC_ROM(1)) cpu(.clk(clk),.rst(rst),.hold(1'b0),.instruction(inst),.mem_in(ram_data),
    .mem_out(data),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),
    .mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
  task tick; begin #1;clk=1;#1;clk=0;#1;end endtask
  task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s seq=%0d call=%0d pc=%0d",msg,seq,call,pc);end endtask
  wire stage_addr=addr>=512&&addr<=875;
  always @(posedge clk)begin
    if(addr<16384)ram_data<=ram[addr];else ram_data<=16'hxxxx;
    if(!rst&&retire)begin
      retired++;
      if(ri)ck((addr>=32&&addr<=139)||stage_addr,"local read bound");
      if(wi)begin
        ck(we&&((addr>=121&&addr<=139)||stage_addr),"local write bound");
        if(stage_addr)begin ck(open_wanted==1,"only accepted OPEN writes stage");frame_writes++;end
        ram[addr]<=data;
      end
    end
    if(!rst&&!retire)ck(!we,"no write without retire");
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("return_pc=%d",return_pc))$fatal(1,"args");
    $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",seqs)!=1)$fatal(1,"fixture");
    for(seq=0;seq<seqs;seq++)begin
      for(j=0;j<16384;j++)ram[j]=16'hdead;
      if($fscanf(f,"%d %d",gen,n)!=2)$fatal(1,"sequence");ram[122]=0;ram[123]=gen;ram[124]=0;ram[125]=0;
      for(call=0;call<n;call++)begin
        for(j=0;j<89;j++)begin if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");ram[32+j]=request[j];end
        for(j=0;j<5;j++)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"state");
        for(j=0;j<364;j++)if($fscanf(f,"%h",stage[j])!=1)$fatal(1,"stage");
        open_wanted=request[0]==1&&want[0]==1;rst=1;tick;rst=0;cycles=0;
        while(pc!==return_pc&&cycles<50010)begin tick;cycles++;end
        ck(pc==return_pc,"bounded return");
        for(j=0;j<5;j++)begin if(ram[121+j]!==want[j])$fatal(1,"state mismatch seq %0d call %0d word %0d actual %h expected %h",seq,call,j,ram[121+j],want[j]);checks++;end
        for(j=0;j<364;j++)begin if(ram[512+j]!==stage[j])$fatal(1,"frame mismatch seq %0d call %0d word %0d",seq,call,j);checks++;end
        for(j=0;j<89;j++)ck(ram[32+j]===request[j],"request unchanged");
        if(open_wanted&&cycles>max_open)max_open=cycles;
        if(!open_wanted&&cycles>max_other)max_other=cycles;
        total+=cycles;total_calls++;
      end
    end
    $display("PASS AES1a synchronous native RTL %0d calls, %0d checks, %0d retires, %0d clocks, %0d stage writes, max open %0d clocks, max other %0d clocks",total_calls,checks,retired,total,frame_writes,max_open,max_other);$finish;
  end
endmodule

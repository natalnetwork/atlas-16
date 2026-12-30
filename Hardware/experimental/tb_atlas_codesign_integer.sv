// Research-only signed arithmetic comparison: actual Hack CPU, isolated
// scratch RAM and test MMIO (not a production address allocation).
`timescale 1ns/1ps
module tb_atlas_codesign_integer;
 parameter integer MODE=0; // 0 actual native routine, 1 integer datapath
 parameter integer RAM_WAIT=0;
 parameter integer IO_WAIT=0;
 reg clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] addr,dataout;
 wire we,valid,rd,wr,retire,busy,error;
 wire [15:0] result;
 reg [15:0] rom[0:32767],ram[0:16383],insn,a,b;
 integer waited=0;
 wire is_io=addr>=32520&&addr<=32524;
 wire use_mem=valid&&(rd||wr);
 wire hold=use_mem&&((waited<(is_io?IO_WAIT:RAM_WAIT))||(is_io&&busy));
 wire [15:0] datain=addr<16384?ram[addr]:addr==32523?{15'b0,error}:addr==32524?result:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(
    .clk(clk),.rst(rst),.hold(hold),.instruction(insn),.mem_in(datain),
    .mem_out(dataout),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),
    .mem_read_intent(rd),.mem_write_intent(wr),.retire(retire),.irq_mode(1'b0),
    .irq_valid(1'b0),.irq_vector(15'b0),.irq_return_request(1'b0),.pc(pc));
 atlas_integer_math_experiment unit_math(.clk(clk),.rst(rst),.start(we&&addr==32522),
    .op(dataout),.a(a),.b(b),.busy(busy),.error(error),.result(result));
 integer retirements,reads,writes,holds,ioholds,io_ops;
 reg [15:0] op,input_a,input_b,want,expect_error;
 always @(posedge clk)begin
    insn<=rom[pc];
    if(rst)begin waited<=0;a<=0;b<=0;end
    else begin
      if(hold)begin waited<=waited+1;holds=holds+1;if(is_io)ioholds=ioholds+1;end
      else waited<=0;
      if(retire)begin
        retirements=retirements+1;if(rd)reads=reads+1;if(wr)writes=writes+1;
        if((rd||wr)&&!((addr>=4293&&addr<=4300)||addr==5876||(MODE!=0&&is_io)))$fatal(1,"unexpected access %d pc %d",addr,pc);
        if(is_io&&(rd||wr)&&MODE!=0)begin
          if(busy)$fatal(1,"retire busy");
          case(io_ops)
            0:begin if(!we||addr!=32520||dataout!==input_a)$fatal(1,"operand A");a<=dataout;end
            1:begin if(!we||addr!=32521||dataout!==input_b)$fatal(1,"operand B");b<=dataout;end
            2:if(!we||addr!=32522||dataout!==op)$fatal(1,"command");
            3:if(!rd||wr||addr!=32523)$fatal(1,"status");
            4:if(!rd||wr||addr!=32524||expect_error)$fatal(1,"result");
            default:$fatal(1,"extra I/O");
          endcase
          io_ops=io_ops+1;
        end
        if(we&&!is_io)begin
          if(!(addr>=4294&&addr<=4300||addr==5876))$fatal(1,"scratch write");
          ram[addr]<=dataout;
        end
      end
    end
 end
 integer f,n,i,j,rc,clocks,ok_pc,err_pc,word_count;
 reg [1023:0] fixture,romfile;
 task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
 initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
       !$value$plusargs("ok=%d",ok_pc)||!$value$plusargs("err=%d",err_pc)||!$value$plusargs("words=%d",word_count))$fatal(1,"args");
    $readmemh(romfile,rom,0,word_count-1);f=$fopen(fixture,"r");
    if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
    for(i=0;i<n;i=i+1)begin
      for(j=4293;j<=4300;j=j+1)ram[j]=16'hdead;
      ram[5876]=16'hdead;ram[4292]=16'hcafe;ram[4301]=16'hbabe;
      if($fscanf(f,"%h %h %h %h %h",op,input_a,input_b,want,expect_error)!=5)$fatal(1,"input");
      ram[4293]=op;ram[4295]=input_a;ram[4294]=input_b;
      rst=1;pulse;rst=0;clocks=0;retirements=0;reads=0;writes=0;holds=0;ioholds=0;io_ops=0;
      while(pc!==ok_pc&&pc!==err_pc&&clocks<10000)begin pulse;clocks=clocks+1;end
      if(pc!==(expect_error?err_pc:ok_pc)||dut.reg_d!==want)$fatal(1,"integer mismatch case %d got %h want %h pc %d",i,dut.reg_d,want,pc);
      if(io_ops!==(MODE?(expect_error?4:5):0))$fatal(1,"I/O count");
      if(clocks!=2*retirements+holds||ram[4292]!==16'hcafe||ram[4301]!==16'hbabe||ram[4293]!==op)$fatal(1,"accounting/guards");
      $display("RESULT %0d %0d %0d %0d %0d %0d %0d",i,clocks,retirements,reads,writes,holds,ioholds);
    end
    $display("PASS mode=%0d wait=%0d cases=%0d",MODE,RAM_WAIT,n);$finish;
 end
endmodule

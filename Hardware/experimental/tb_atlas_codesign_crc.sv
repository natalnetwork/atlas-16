// Research-only fixture: actual synchronous-ROM Hack CPU with isolated local
// RAM and explicit configurable memory waits. No production MMIO addresses.
`timescale 1ns/1ps
module tb_atlas_codesign_crc;
    parameter integer MODE=0; // 0 native; 1 serial; 2 parallel
    parameter integer RAM_WAIT=0;
    parameter integer IO_WAIT=0;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dataout;
    wire we,valid,rd,wr,retire;
    reg [15:0] rom[0:32767],ram[0:16383],insn;
    wire is_io=addr>=32512 && addr<=32515;
    wire busy;
    wire [31:0] crc;
    integer waited=0;
    wire use_mem=valid&&(rd||wr);
    wire need_wait=use_mem&&(waited<(is_io?IO_WAIT:RAM_WAIT));
    wire hazard=use_mem&&is_io&&busy;
    wire hold=need_wait||hazard;
    wire [15:0] datain=addr<16384?ram[addr]:addr==32514?crc[31:16]:addr==32515?crc[15:0]:16'hxxxx;
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(
      .clk(clk),.rst(rst),.hold(hold),.instruction(insn),.mem_in(datain),
      .mem_out(dataout),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),
      .mem_read_intent(rd),.mem_write_intent(wr),.retire(retire),
      .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_return_request(1'b0),.pc(pc));
    `ifdef ATLAS_CRC_MAPPED
    atlas_crc32_experiment unit_crc(.clk(clk),.rst(rst),
`else
    atlas_crc32_experiment #(.PARALLEL(MODE==2)) unit_crc(.clk(clk),.rst(rst),
`endif
      .start(we&&addr==32512),.push(we&&addr==32513),.word_in(dataout),.busy(busy),.crc(crc));
    integer nret,reads,writes,holds,ioholds,io_starts,io_pushes,io_reads;
    reg [15:0] input_words[0:18];
    always @(posedge clk) begin
      insn<=rom[pc];
      if(rst)waited<=0;
      else begin
        if(hold) waited<=waited+1; else waited<=0;
        if(hold) begin holds=holds+1;if(is_io)ioholds=ioholds+1;end
        if(retire) begin
          nret=nret+1; if(rd)reads=reads+1;if(wr)writes=writes+1;
          if((rd||wr) && !(addr>=280&&addr<=299 || addr>=450&&addr<=468 || MODE!=0&&is_io))
            $fatal(1,"unexpected access %d pc %d",addr,pc);
          if(is_io&&(rd||wr)&&MODE!=0)begin
            if(busy)$fatal(1,"retire while device busy");
            if(we&&addr==32512)begin
              if(io_starts!=0||io_pushes!=0||dataout!=0)$fatal(1,"bad reset command");io_starts=io_starts+1;
            end else if(we&&addr==32513)begin
              if(io_starts!=1||io_pushes>=19||dataout!==input_words[io_pushes])$fatal(1,"bad input %d",io_pushes);
              io_pushes=io_pushes+1;
            end else if(rd&&!wr&&addr==32514)begin
              if(io_pushes!=19||io_reads!=0)$fatal(1,"bad high read");io_reads=io_reads+1;
            end else if(rd&&!wr&&addr==32515)begin
              if(io_pushes!=19||io_reads!=1)$fatal(1,"bad low read");io_reads=io_reads+1;
            end else $fatal(1,"unexpected device operation");
          end
          if(we&&!is_io) begin
            if(addr<280||addr>298)$fatal(1,"unexpected write %d",addr);
            ram[addr]<=dataout;
          end
        end
      end
    end
    integer f,n,i,j,rc,clocks,stop_pc,word_count;
    reg [31:0] expected;
    reg [1023:0] fixture,romfile;
    task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
    initial begin
      if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
         !$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("words=%d",word_count))$fatal(1,"args");
      $readmemh(romfile,rom,0,word_count-1);
      f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
      for(i=0;i<n;i=i+1)begin
        for(j=280;j<299;j=j+1)ram[j]=16'hdead;
        ram[299]=stop_pc;ram[279]=16'hcafe;ram[300]=16'hbabe;
        for(j=0;j<19;j=j+1)begin
          if($fscanf(f,"%h",input_words[j])!=1)$fatal(1,"input word");
          ram[450+j]=input_words[j];
        end
        if($fscanf(f,"%h",expected)!=1)$fatal(1,"expected");
        rst=1;pulse;rst=0;clocks=0;nret=0;reads=0;writes=0;holds=0;ioholds=0;io_starts=0;io_pushes=0;io_reads=0;
        while(pc!==stop_pc&&clocks<100000)begin pulse;clocks=clocks+1;end
        if(pc!==stop_pc)$fatal(1,"timeout %d mode %d",i,MODE);
        if({ram[281],ram[282]}!==expected)$fatal(1,"CRC mismatch case %d got %h expected %h",i,{ram[281],ram[282]},expected);
        if(MODE!=0&&(io_starts!=1||io_pushes!=19||io_reads!=2))$fatal(1,"incomplete I/O");
        if(MODE==0&&(io_starts||io_pushes||io_reads))$fatal(1,"baseline I/O");
        if(clocks!=2*nret+holds)$fatal(1,"cycle accounting");
        if(ram[279]!==16'hcafe||ram[300]!==16'hbabe||ram[299]!==stop_pc)$fatal(1,"guard");
        for(j=0;j<19;j=j+1)if(ram[450+j]!==input_words[j])$fatal(1,"input mutated");
        $display("RESULT %0d %0d %0d %0d %0d %0d %0d",i,clocks,nret,reads,writes,holds,ioholds);
      end
      $display("PASS mode=%0d ram_wait=%0d io_wait=%0d cases=%0d",MODE,RAM_WAIT,IO_WAIT,n);
      $finish;
    end
endmodule

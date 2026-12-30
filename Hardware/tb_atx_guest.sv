// CPU RTL executing assembled guest ATX1 (test-only reset trampoline;
// behavioral asynchronous data RAM and ROM, no board/timing claim).
`timescale 1ns/1ps
module tb_atx_guest;
    reg clk=0, rst=1;
    wire [14:0] pc;
    wire [15:0] addr, dataout;
    wire write_enable;
    reg [15:0] rom[0:32767];
    reg [15:0] ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] datain=addr<16384 ? ram[addr] : 16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
                 .mem_in(datain),.mem_out(dataout),.mem_addr(addr),
                 .mem_write(write_enable),.pc(pc));
    integer n,f,rc,i,j,k,limit,cycles,total;
    integer fs_status,size_bytes,word_count,expected_status,expected_value,expected_len,expected_steps,expected_byte;
    integer return_pc;
    reg [15:0] image_word;
    reg [1023:0] fixture,romfile;
    task pulse;
        begin #1; clk=1; #1; clk=0; #1; end
    endtask
    always @(posedge clk) begin
        if(!rst) begin
            if(insn[15] && insn[12] && !(addr==44 || addr==131 ||
              (addr>=4096 && addr<limit) || (addr>=9216 && addr<9664)))
                $fatal(1,"ATX out-of-range read addr=%h pc=%h case=%d",addr,pc,i);
            if(write_enable) begin
                if(addr<9217 || addr>=9664) $fatal(1,"ATX out-of-range write %h",addr);
                ram[addr]<=dataout;
            end
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile) || !$value$plusargs("fixture=%s",fixture) ||
           !$value$plusargs("return_pc=%d",return_pc)) $fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);
        f=$fopen(fixture,"r");
        if(!f || $fscanf(f,"%d",n)!=1 || n<1) $fatal(1,"bad fixture");
        for(j=0;j<16384;j=j+1) ram[j]=16'hdead;
        total=0;
        for(i=0;i<n;i=i+1) begin
            rc=$fscanf(f,"%d %d %d %d %d %d %d",fs_status,size_bytes,word_count,
                expected_status,expected_value,expected_len,expected_steps);
            if(rc!=7 || word_count<0 || word_count>2048 || expected_len<0 || expected_len>256)
                $fatal(1,"bad case header %d",i);
            ram[44]=fs_status; ram[131]=size_bytes;
            ram[9216]=return_pc; limit=4096+word_count;
            for(j=0;j<word_count;j=j+1) begin
                if($fscanf(f,"%h",image_word)!=1) $fatal(1,"bad image");
                ram[4096+j]=image_word;
            end
            rst=1; pulse; rst=0;
            cycles=0;
            while(pc!==return_pc && cycles<1200000) begin pulse; cycles=cycles+1; end
            if(pc!==return_pc) $fatal(1,"CPU instruction timeout case=%d",i);
            total=total+cycles;
            if(ram[9217]!==expected_status || ram[9218]!==expected_value ||
               ram[9219]!==expected_len || ram[9220]!==expected_steps)
                $fatal(1,"result mismatch case=%d status=%d value=%h length=%d steps=%d",i,ram[9217],ram[9218],ram[9219],ram[9220]);
            for(k=0;k<expected_len;k=k+1) begin
                if($fscanf(f,"%h",expected_byte)!=1 || ram[9408+k]!==expected_byte)
                    $fatal(1,"output mismatch case=%d byte=%d",i,k);
            end
            if($test$plusargs("profile"))
                $display("PROFILE case=%0d clocks=%0d status=%0d value=%0d steps=%0d",i,cycles,expected_status,expected_value,expected_steps);
        end
        $fclose(f);
        $display("PASS %0d ATX real CPU RTL cases, %0d retired instructions",n,total);
        $finish;
    end
endmodule

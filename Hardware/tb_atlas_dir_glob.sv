// Exact linked common ROM executing native mask scan on real Hack CPU.
// Test trampoline only; no physical timing/profile claim.
`timescale 1ns/1ps
module tb_atlas_dir_glob;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dataout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],cache[0:2303],bits_expected[0:15];
    wire [15:0] insn=rom[pc];
    wire [15:0] datain=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(datain),
        .mem_out(dataout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,n,i,j,rc,count,len,wanted,cycles,total,stop_pc;
    reg [15:0] fixture_word;
    reg [1023:0] fixture,romfile;
    task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
    always @(posedge clk) if(!rst)begin
        if(insn[15]&&insn[12]&&!(addr==43||addr==44||addr==47||addr==155||addr==157||addr==189||
            (addr>=160&&addr<=183)||(addr>=238&&addr<=254)||(addr>=6912&&addr<9216)||
            (addr>=13763&&addr<=13799)||(addr>=13974&&addr<=13999)))
            $fatal(1,"DIR unexpected read %d pc %d",addr,pc);
        if(we)begin
            if(!(addr==155||(addr>=238&&addr<=254)||(addr>=13763&&addr<=13799)||(addr>=13974&&addr<=13999)))
                $fatal(1,"DIR unexpected write %d pc %d",addr,pc);
            ram[addr]<=dataout;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("stop=%d",stop_pc))$fatal(1,"args");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
        total=0;
        for(i=0;i<n;i=i+1)begin
            for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
            rc=$fscanf(f,"%d %d %d",count,len,wanted);
            if(rc!=3||count<1||count>256||len<5||len>24)$fatal(1,"header");
            ram[43]=0;ram[44]=8;ram[47]=count;ram[155]=1;ram[157]=len;ram[189]=1;ram[245]=count;
            for(j=0;j<len;j=j+1)begin if($fscanf(f,"%h",fixture_word)!=1)$fatal(1,"line");ram[160+j]=fixture_word;end
            for(j=0;j<count*9;j=j+1)begin
                if($fscanf(f,"%h",fixture_word)!=1)$fatal(1,"cache");cache[j]=fixture_word;
                ram[6912+j]=cache[j];
            end
            for(j=0;j<16;j=j+1)begin if($fscanf(f,"%h",fixture_word)!=1)$fatal(1,"oracle bits");bits_expected[j]=fixture_word;end
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==stop_pc&&cycles<6000000)begin pulse;cycles=cycles+1;end
            if(pc!==stop_pc)$fatal(1,"DIR timeout %d pc=%d",i,pc);
            if(ram[13996]!==wanted)$fatal(1,"count %d expected %d actual %d",i,wanted,ram[13996]);
            for(j=0;j<16;j=j+1)if(ram[13763+j]!==bits_expected[j])$fatal(1,"bitmap case %d word %d",i,j);
            for(j=0;j<count*9;j=j+1)if(ram[6912+j]!==cache[j])$fatal(1,"cache mutated");
            total=total+cycles;
        end
        $display("PASS %0d actual linked native DIR mask CPU RTL vectors, %0d retired instructions, bitmap and read-only cache",n,total);
        $finish;
    end
endmodule

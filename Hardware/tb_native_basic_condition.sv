// Actual CPU RTL for signed condition evaluation and source length restore.
`timescale 1ns/1ps
module tb_native_basic_condition;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,start,status,result,ret,cycles,total=0,reads=0,writes=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4096+n&&addr<4224)||(addr>=4224&&addr<4276)||
                 (addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)||(addr>=4580&&addr<=4595)))
                $fatal(1,"invalid condition read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!((addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)||(addr>=4581&&addr<=4595)))
                $fatal(1,"invalid condition write case %0d addr %h pc %h",i,addr,pc);
            ram[addr]<=dout;writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("return_pc=%d",ret))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(j=4224;j<4276;j=j+1)ram[j]=0;
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d",n,start,status,result)!=4)$fatal(1,"bad case");
            for(j=4096;j<4224;j=j+1)ram[j]=16'hdead;
            for(j=0;j<n;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");ram[4096+j]=wordval;end
            ram[4280]=n;ram[4284]=start;ram[4580]=ret;ram[4581]=0;ram[4582]=16'ha55a;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<100000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[4581]!==16'(status)||ram[4582]!==16'(result)||ram[4280]!==16'(n))
                $fatal(1,"condition case %0d status %h truth %h len %h expected %h %h %h",i,ram[4581],ram[4582],ram[4280],status,result,n);
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native BASIC condition actual CPU RTL %0d cases, %0d retires, %0d guarded reads, %0d guarded writes",count,total,reads,writes);
        $finish;
    end
endmodule

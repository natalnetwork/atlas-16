// Actual Hack CPU RTL: isolated BASIC numeric statement interpreter.
// Persistent variables across lines, per-line transactional errors.
`timescale 1ns/1ps
module tb_native_basic_line;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,status,result,kind,ret,cycles,total=0,reads=0,writes=0,assignwrites=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4096+n&&addr<4224)||(addr>=4224&&addr<4276)||
                 (addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)||(addr>=4450&&addr<=4475)))
                $fatal(1,"invalid source/scratch read line %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!((addr>=4224&&addr<4276)||(addr>=4281&&addr<=4301)||
                 (addr>=4320&&addr<4448)||(addr>=4451&&addr<=4475)))
                $fatal(1,"invalid native BASIC write line %0d addr %h pc %h",i,addr,pc);
            if(addr>=4224&&addr<4276)begin
                if(status!=1||kind!=1)$fatal(1,"state changed for failing/nonassignment line %0d",i);
                assignwrites=assignwrites+1;
            end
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
        ram[4450]=ret;ram[4451]=0;ram[4452]=16'ha55a;ram[4453]=0;
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d",n,status,result,kind)!=4)$fatal(1,"bad case");
            for(j=4096;j<4224;j=j+1)ram[j]=16'hdead;
            for(j=0;j<n&&j<128;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");
                ram[4096+j]=wordval;
            end
            ram[4280]=n;rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<100000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[4451]!==16'(status)||ram[4452]!==16'(result)||ram[4453]!==16'(kind))
                $fatal(1,"native BASIC line %0d status %h result %h kind %h expected %h %h %h",i,ram[4451],ram[4452],ram[4453],status,result,kind);
            for(j=4224;j<4276;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[j]!==wordval)$fatal(1,"variable state mismatch line %0d addr %d",i,j);
            end
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native BASIC statements actual CPU RTL %0d lines, %0d retires, %0d guarded reads, %0d guarded writes, %0d assignment writes",count,total,reads,writes,assignwrites);
        $finish;
    end
endmodule

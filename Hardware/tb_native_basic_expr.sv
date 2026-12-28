// Actual Hack CPU RTL executes isolated native BASIC expression source.
// Guard every source/variable/control/scratch access; no MMIO permitted.
`timescale 1ns/1ps
module tb_native_basic_expr;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],vars[0:25],flags[0:25];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,status,result,ret,cycles,total=0,reads=0,writes=0;
    reg[1023:0] romfile,fixture;
    reg [15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4096+n&&addr<4224)||(addr>=4224&&addr<4276)||
                 (addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)))
                $fatal(1,"invalid source/scratch read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!(addr==4281||addr==4282||(addr>=4284&&addr<=4301)||(addr>=4320&&addr<4448)))
                $fatal(1,"invalid native BASIC write case %0d addr %h pc %h",i,addr,pc);
            ram[addr]<=dout;writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("return_pc=%d",ret))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        for(j=0;j<26;j=j+1)if($fscanf(f,"%h",vars[j])!=1)$fatal(1,"bad vars");
        for(j=0;j<26;j=j+1)if($fscanf(f,"%h",flags[j])!=1)$fatal(1,"bad flags");
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d",n,status,result)!=3)$fatal(1,"bad case");
            for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
            for(j=0;j<n&&j<128;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");
                ram[4096+j]=wordval;
            end
            for(j=0;j<26;j=j+1)begin ram[4224+j]=vars[j];ram[4250+j]=flags[j];end
            ram[4280]=n;ram[4281]=0;ram[4282]=16'ha55a;ram[4283]=ret;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<100000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[4281]!==16'(status)||ram[4282]!==16'(result))
                $fatal(1,"native BASIC case %0d actual status %h result %h expected %h %h",i,ram[4281],ram[4282],status,result);
            for(j=0;j<26;j=j+1)if(ram[4224+j]!==vars[j]||ram[4250+j]!==flags[j])
                $fatal(1,"native BASIC variable altered");
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native BASIC expression actual CPU RTL %0d cases, %0d retired instructions, %0d guarded reads, %0d guarded writes",count,total,reads,writes);
        $finish;
    end
endmodule

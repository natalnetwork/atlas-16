// Exact linked native shell prefix dispatch on real Hack CPU RTL.
// Fixture starts at the trusted SHELL_DISPATCH entry, never executes
// the command handler. Only temporary fold/compare scratch is writable.
`timescale 1ns/1ps
module tb_native_shell_key_match;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],input_words[0:23];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,overflow,target,cycles,total=0,reads=0,writes=0,checks=0;
    reg[1023:0] romfile,fixture;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=157&&addr<=186)||(addr>=4708&&addr<4732)))
                $fatal(1,"shell dispatch unexpected read %h at pc %h",addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!(addr==159||addr==185||addr==186||(addr>=4708&&addr<4732)))
                $fatal(1,"shell dispatch unexpected write %h at pc %h",addr,pc);
            ram[addr]<=dout;writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d",n,overflow,target)!=3)$fatal(1,"bad vector");
            ram[157]=n;ram[158]=overflow;
            for(j=0;j<24;j=j+1)begin
                if($fscanf(f,"%h",input_words[j])!=1)$fatal(1,"bad source");
                ram[160+j]=input_words[j];ram[4708+j]=16'hbeef;
            end
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==target&&cycles<3000)begin pulse;cycles=cycles+1;end
            if(pc!==target)$fatal(1,"case %0d wrong target %h expected %h",i,pc,target);
            for(j=0;j<24;j=j+1)begin
                if(ram[160+j]!==input_words[j])$fatal(1,"source modified");
                checks=checks+1;
            end
            if(ram[157]!==16'(n)||ram[158]!==16'(overflow))$fatal(1,"length/overflow modified");
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS shell packed key actual CPU RTL %0d input vectors, %0d retired instructions, %0d guarded reads, %0d guarded writes, %0d source word checks",count,total,reads,writes,checks);
        $finish;
    end
endmodule

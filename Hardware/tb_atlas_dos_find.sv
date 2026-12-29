// Isolated test-placement AtlasDOS native service; no board/address ABI.
`timescale 1ns/1ps
module tb_atlas_dos_find;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dataout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],cache[0:2303],request[0:24],want[0:11];
    wire [15:0] insn=rom[pc];
    wire [15:0] datain=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(datain),
        .mem_out(dataout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,n,i,j,k,rc,count,calls,cycles,total,total_calls,stop_pc,initial_token;
    reg [15:0] fixture_word;
    reg [1023:0] fixture,romfile;
    task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
    always @(posedge clk) if(!rst)begin
        if(insn[15]&&insn[12]&&!((addr>=32&&addr<=120)||(addr>=256&&addr<384)||(addr>=6912&&addr<9216)))
            $fatal(1,"DOS unexpected read %d pc %d",addr,pc);
        if(we)begin
            if(!((addr>=59&&addr<=120)||(addr>=256&&addr<384)))
                $fatal(1,"DOS unexpected write %d pc %d",addr,pc);
            ram[addr]<=dataout;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("stop=%d",stop_pc))$fatal(1,"args");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
        total=0;total_calls=0;
        for(i=0;i<n;i=i+1)begin
            for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
            rc=$fscanf(f,"%d %d %d",count,initial_token,calls);
            if(rc!=3||count<0||count>256||initial_token<0||initial_token>65535||calls<1)$fatal(1,"header");
            ram[72]=initial_token;ram[73]=0;ram[74]=0;
            for(j=256;j<384;j=j+1)ram[j]=0;
            for(j=0;j<2304;j=j+1)cache[j]=16'hdead;
            for(j=0;j<count*9;j=j+1)begin
                if($fscanf(f,"%h",fixture_word)!=1)$fatal(1,"cache");
                cache[j]=fixture_word;ram[6912+j]=fixture_word;
            end
            for(k=0;k<calls;k=k+1)begin
                for(j=0;j<25;j=j+1)begin
                    if($fscanf(f,"%h",fixture_word)!=1)$fatal(1,"request");
                    request[j]=fixture_word;ram[32+j]=fixture_word;
                end
                for(j=0;j<12;j=j+1)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"expected");
                rst=1;pulse;rst=0;cycles=0;
                while(pc!==stop_pc&&cycles<30000)begin pulse;cycles=cycles+1;end
                if(pc!==stop_pc)$fatal(1,"DOS timeout fixture %d call %d pc=%d",i,k,pc);
                for(j=0;j<12;j=j+1)if(ram[59+j]!==want[j])$fatal(1,"output fixture %d call %d word %d expected %h actual %h",i,k,j,want[j],ram[59+j]);
                for(j=0;j<25;j=j+1)if(ram[32+j]!==request[j])$fatal(1,"request mutated");
                for(j=0;j<2304;j=j+1)if(ram[6912+j]!==cache[j])$fatal(1,"cache mutated");
                total=total+cycles;total_calls=total_calls+1;
            end
        end
        $display("PASS AtlasDOS isolated native CPU RTL %0d calls, %0d retired instructions",total_calls,total);
        $finish;
    end
endmodule

// Actual CPU RTL data-only configured lexical word classifier.
`timescale 1ns/1ps
module tb_native_word_class;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,token_len,blank,status,result,ret,cycles,total=0,reads=0,writes=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4096+n&&addr<6144)||(addr>=6144&&addr<6144+token_len&&addr<6208)||(addr>=6220&&addr<=6246)))
                $fatal(1,"invalid lexical setup/token read %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!(addr>=6224&&addr<=6246))$fatal(1,"invalid lexical setup write %0d addr %h pc %h",i,addr,pc);
            ram[addr]<=dout;writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("return_pc=%d",ret))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d",n,token_len,blank,status,result)!=5)$fatal(1,"bad case");
            for(j=0;j<n;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad table");ram[4096+j]=wordval;end
            for(j=0;j<token_len&&j<64;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad token");ram[6144+j]=wordval;end
            ram[6220]=n;ram[6221]=token_len;ram[6222]=blank;ram[6223]=ret;ram[6224]=0;ram[6225]=16'ha55a;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<250000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[6224]!==16'(status)||ram[6225]!==16'(result))
                $fatal(1,"lexical case %0d status %h class %h expected %h %h",i,ram[6224],ram[6225],status,result);
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native word classifier actual CPU RTL %0d cases, %0d retires, %0d guarded reads, %0d guarded writes",count,total,reads,writes);
        $finish;
    end
endmodule

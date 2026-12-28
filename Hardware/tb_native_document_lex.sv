// Actual Hack CPU RTL executes configured document scanner and word classifier.
// All source/rule/token accesses guarded. No device I/O; committed classes
// compared to independently evaluated JS oracle fixtures.
`timescale 1ns/1ps
module tb_native_document_lex;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,nword,nrules,nsource,status,nclass,ret,cycles,total=0,reads=0,writes=0,checks=0;
    reg[1023:0] romfile,fixture;
    reg [15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4096+nword&&addr<6144)||(addr>=6144&&addr<6144+ram[6221]&&addr<6208)||
                 (addr>=6220&&addr<=6246)||(addr>=6400&&addr<6400+nrules&&addr<6500)||
                 (addr>=6500&&addr<=6559)||(addr>=7168&&addr<7168+nsource&&addr<8192)||
                 (addr>=8192&&addr<8192+nsource&&addr<9216)))
                $fatal(1,"invalid lexical read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!((addr>=6144&&addr<6208)||(addr>=6220&&addr<=6246)||
                 (addr>=6500&&addr<6510)||(addr>=6514&&addr<=6559)||
                 (addr>=8192&&addr<8192+nsource&&addr<9216)||
                 (addr>=9216&&addr<9216+nsource&&addr<10240&&status==1)))
                $fatal(1,"invalid lexical write case %0d addr %h pc %h",i,addr,pc);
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
            if($fscanf(f,"%d %d %d %d %d",nword,nrules,nsource,status,nclass)!=5)$fatal(1,"bad case");
            for(j=0;j<nword;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad word table");ram[4096+j]=wordval;end
            for(j=0;j<nrules;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad rules");ram[6400+j]=wordval;end
            for(j=0;j<nsource&&j<1024;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");ram[7168+j]=wordval;end
            for(j=9216;j<10240;j=j+1)ram[j]=16'ha55a;
            ram[6510]=nword;ram[6511]=nrules;ram[6512]=nsource;ram[6513]=ret;ram[6514]=0;ram[6515]=16'ha55a;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<10000000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[6514]!==16'(status)||ram[6515]!==(status==1?16'(nsource):16'ha55a))
                $fatal(1,"document lexical case %0d status %h count %h expected %h %h",i,ram[6514],ram[6515],status,nsource);
            for(j=0;j<nclass;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[9216+j]!==wordval)$fatal(1,"class mismatch case %0d char %0d",i,j);
                checks=checks+1;
            end
            for(j=9216+nclass;j<10240;j=j+1)begin
                if(ram[j]!==16'ha55a)$fatal(1,"partial lexical publication case %0d addr %0d",i,j);
                checks=checks+1;
            end
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native document lexical actual CPU RTL %0d cases, %0d retires, %0d guarded reads, %0d guarded writes, %0d committed class/rollback checks",count,total,reads,writes,checks);
        $finish;
    end
endmodule

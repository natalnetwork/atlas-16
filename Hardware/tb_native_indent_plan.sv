// Actual CPU RTL planner, optionally preceded by actual document lexer.
// Guard all accesses and verify class spans, exact plan, transactional errors.
`timescale 1ns/1ps
module tb_native_indent_plan #(parameter CHAIN=0);
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],classes[0:1023];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,ntable,nsource,caret,nclass,status,nword,nrules,ret,cycles,total=0,reads=0,writes=0,checks=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr==6515)||(addr>=6560&&addr<=6655)||(addr>=6656&&addr<6656+ntable&&addr<7168)||
                 (addr>=7168&&addr<7168+nsource&&addr<8192)||(addr>=9216&&addr<9216+nclass&&addr<10240)||
                 (CHAIN&&((addr>=4096&&addr<4096+nword&&addr<6144)||(addr>=6144&&addr<6144+ram[6221]&&addr<6208)||
                   (addr>=6220&&addr<=6246)||(addr>=6400&&addr<6400+nrules&&addr<6500)||(addr>=6500&&addr<=6559)||
                   (addr>=8192&&addr<8192+caret&&addr<9216)))))
                $fatal(1,"invalid indentation read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!((addr>=6564&&addr<=6655)||(CHAIN&&((addr>=6144&&addr<6208)||(addr>=6220&&addr<=6246)||
                 (addr>=6500&&addr<6510)||(addr>=6513&&addr<=6559)||(addr>=8192&&addr<8192+caret&&addr<9216)||
                 (addr>=9216&&addr<9216+caret&&addr<10240)))))
                $fatal(1,"invalid indentation write case %0d addr %h pc %h",i,addr,pc);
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
            if($fscanf(f,"%d %d %d %d %d %d %d",ntable,nsource,caret,nclass,status,nword,nrules)!=7)$fatal(1,"bad case");
            for(j=0;j<ntable;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad indent table");ram[6656+j]=wordval;end
            for(j=0;j<nsource;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");ram[7168+j]=wordval;end
            for(j=0;j<nword;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad word table");ram[4096+j]=wordval;end
            for(j=0;j<nrules;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad rules");ram[6400+j]=wordval;end
            for(j=9216;j<10240;j=j+1)ram[j]=16'hdead;
            for(j=0;j<nclass;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad class");
                classes[j]=wordval;if(!CHAIN)ram[9216+j]=wordval;
            end
            ram[6510]=nword;ram[6511]=nrules;ram[6512]=caret;ram[6515]=CHAIN?16'ha55a:16'(nclass);
            ram[6560]=nsource;ram[6561]=caret;ram[6562]=ntable;ram[6563]=ret;ram[6564]=0;
            for(j=6565;j<=6570;j=j+1)ram[j]=16'ha55a;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<12000000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[6564]!==16'(status))$fatal(1,"indent case %0d status %h expected %h",i,ram[6564],status);
            for(j=6565;j<=6570;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[j]!==wordval)$fatal(1,"indent mismatch case %0d addr %0d actual %h expected %h",i,j,ram[j],wordval);
                checks=checks+1;
            end
            for(j=0;j<nclass;j=j+1)begin
                if(ram[9216+j]!==classes[j])$fatal(1,"lexical class mismatch case %0d char %0d",i,j);
                checks=checks+1;
            end
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native indent actual CPU RTL chain=%0d %0d cases, %0d retires, %0d guarded reads, %0d guarded writes, %0d plan/class checks",CHAIN,count,total,reads,writes,checks);
        $finish;
    end
endmodule

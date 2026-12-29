// Actual Hack CPU RTL isolated source index and structured control flow.
// Guard every source/work-area access and compare independently built index.
`timescale 1ns/1ps
module tb_native_basic_control #(parameter FOR_TEST=0, TEXT_TEST=0);
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383];
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,budget,status,result,nout,errline,nidx,ret,cycles,total=0,reads=0,writes=0,idx_checks=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(!((addr>=4096&&addr<4224)||(addr>=4224&&addr<4276)||
                 (addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)||(addr>=4450&&addr<=4475)||
                 (addr>=4480&&addr<=4485)||(addr>=4512&&addr<4576)||(addr>=4580&&addr<=4595)||
                 (addr>=4600&&addr<=4672)||(FOR_TEST&&addr>=4673&&addr<=4687)||(TEXT_TEST&&(addr==4688||(addr>=4800&&addr<4864)))||(addr>=256&&addr<256+n&&addr<2304)||
                 (addr>=2304&&addr<2304+7*ram[4602]&&addr<4096)))
                $fatal(1,"invalid source/index/scratch read program %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!((addr>=4096&&addr<4276)||(addr>=4280&&addr<=4301)||
                 (addr>=4320&&addr<4448)||(addr>=4450&&addr<=4475)||
                 (addr>=4482&&addr<=4485)||(addr>=4512&&addr<4576)||(addr>=4580&&addr<=4595)||
                 (addr>=4601&&addr<=4672)||(FOR_TEST&&addr>=4673&&addr<=4687)||(TEXT_TEST&&(addr==4688||(addr>=4800&&addr<4864)))||(addr>=2304&&addr<2304+7*ram[4602]&&addr<4096)||
                 (addr>=10240&&addr<10272)))
                $fatal(1,"invalid native BASIC control write program %0d addr %h pc %h",i,addr,pc);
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
            if($fscanf(f,"%d %d %d %d %d %d %d",n,budget,status,result,nout,errline,nidx)!=7)$fatal(1,"bad case");
            for(j=256;j<2304;j=j+1)ram[j]=16'hdead;
            for(j=0;j<n&&j<2048;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");
                ram[256+j]=wordval;
            end
            ram[4480]=ret;ram[4481]=n;ram[4482]=0;ram[4483]=99;ram[4484]=99;ram[4485]=99;ram[4600]=budget;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<1500000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[4482]!==16'(status)||ram[4483]!==16'(result)||ram[4484]!==16'(nout)||ram[4485]!==16'(errline)||ram[4600]!==16'(budget))
                $fatal(1,"control program %0d status %h result %h count %h line %h expected %h %h %h %h",i,ram[4482],ram[4483],ram[4484],ram[4485],status,result,nout,errline);
            for(j=0;j<nout;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[4512+j]!==wordval)$fatal(1,"output mismatch case %0d word %0d",i,j);
            end
            if(TEXT_TEST)for(j=0;j<nout;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[4800+j]!==wordval)$fatal(1,"output tag mismatch case %0d word %0d",i,j);
            end
            for(j=0;j<nidx;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[2304+j]!==wordval)$fatal(1,"index mismatch case %0d word %0d",i,j);
                idx_checks=idx_checks+1;
            end
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native BASIC structured actual CPU RTL %0d programs, %0d retires, %0d guarded reads, %0d guarded writes, %0d index words",count,total,reads,writes,idx_checks);
        $finish;
    end
endmodule

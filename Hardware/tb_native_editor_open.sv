// Real CPU RTL verifies native OPEN normalization, bank write/readback
// and one-shot seed before publishing any editor state or frame.
`timescale 1ns/1ps
module tb_native_editor_open #(parameter integer IDENTITY=1);
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],seed[0:4095],want[0:1023];
    reg [15:0] selector=16'h4567;
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr==16'h6430 ? selector : addr>=16'h7000 ? seed[addr[11:0]] : addr<16384 ? ram[addr] : 16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,expected_len,result,inject,normal,seed_pc,manifest,readerr,quarantine,done_pc,format_pc,ret,cycles,total=0,reads=0,writes=0,ext_reads=0,ext_writes=0,checks=0,w0;
    reg [15:0] w;
    reg[1023:0] romfile,fixture;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    task run(input integer entry,input integer target);begin
        ram[13]=entry;rst=1;pulse;rst=0;cycles=0;
        while(pc!==target&&cycles<500000)begin pulse;cycles=cycles+1;end
        if(pc!==target)$fatal(1,"case %0d entry %d expected pc %d got %d",i,entry,target,pc);
        total=total+cycles;
    end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(addr>=16'h7000)begin
                if(selector[13:0]!==217||addr[11:0]>=1024)$fatal(1,"unauthorized seed read");
                ext_reads=ext_reads+1;
            end else if(!((addr==13||addr==131||addr==14760||addr==16'h6430)||(addr>=256&&addr<=1343)||(addr>=2800&&addr<=2916)||(addr>=9905&&addr<=9925)))
                $fatal(1,"OPEN read at %h pc %h",addr,pc);
            reads=reads+1;
        end
        if(we)begin
            writes=writes+1;
            if(addr==16'h6430)begin
                if(!((dout==217)||(dout==16601)||(dout==16'h4567)||(dout==210)))$fatal(1,"invalid selector");
                if(!(inject==1&&dout==217)&&!(inject==2&&dout==16'h4567))selector<=dout;
            end else if(addr>=16'h7000)begin
                if(selector!==217||addr[11:0]>=1024)$fatal(1,"unauthorized seed write");
                seed[addr[11:0]]<=dout;ext_writes=ext_writes+1;
            end else begin
                if(!((addr>=256&&addr<=1343)||(addr>=2800&&addr<=2916)||(addr>=9905&&addr<=9925)||(addr==9664)))
                    $fatal(1,"OPEN invalid local write %h pc %h",addr,pc);
                ram[addr]<=dout;
            end
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("normal=%d",normal)||!$value$plusargs("seed_pc=%d",seed_pc)||
           !$value$plusargs("manifest=%d",manifest)||!$value$plusargs("readerr=%d",readerr)||
           !$value$plusargs("quarantine=%d",quarantine)||!$value$plusargs("done_pc=%d",done_pc)||
           !$value$plusargs("format_pc=%d",format_pc))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"invalid fixture");
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d",n,expected_len,result,inject)!=4)$fatal(1,"invalid case");
            for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
            for(j=0;j<4096;j=j+1)seed[j]=16'hbeef;
            for(j=0;j<n;j=j+1)begin
                if($fscanf(f,"%h",w)!=1)$fatal(1,"bad input");
                ram[256+j]=w;
            end
            for(j=0;j<expected_len;j=j+1)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"bad expected");
            ram[131]=n;ram[9917]=0;selector=16'h4567;w0=ext_writes;
            ret=(result==0)?manifest:(result==1)?readerr:quarantine;
            run(normal,ret);
            if(result!=0)begin
                if(ram[9917]!==0)$fatal(1,"failed OPEN seed published");
                if(result!=2&&selector!==16'h4567)$fatal(1,"failed OPEN selector not restored");
                if(inject!=2&&ext_writes!=w0)$fatal(1,"invalid source/select wrote seed");
            end else begin
                if(ram[9917]!==1||ram[9919]!==16'(expected_len)||selector!==16'h4567||ext_writes-w0!=expected_len)
                    $fatal(1,"bad seed publication");
                for(j=0;j<expected_len;j=j+1)begin
                    if(seed[j]!==want[j])$fatal(1,"bad seed %0d",j);
                    checks=checks+1;
                end
                for(j=0;j<1024;j=j+1)ram[320+j]=16'hcafe;
                selector=210;ram[14760]=2048;ram[9905]=16'(IDENTITY);ram[2801]=0;ram[2807]=0;
                if(inject==3&&expected_len>0)seed[0]=seed[0]^1;
                run(seed_pc,inject==3?format_pc:done_pc);
                if(ram[9917]!==0)$fatal(1,"seed not consumed exactly once");
                if(inject!=3)begin
                    if(selector!==210||ram[2850]!==16'(expected_len))$fatal(1,"bad seed restore/length");
                    for(j=0;j<expected_len;j=j+1)begin
                        if(ram[320+j]!==want[j])$fatal(1,"bad seed copy %0d",j);
                        checks=checks+1;
                    end
                    if(expected_len<1024&&ram[320+expected_len]!==16'hcafe)$fatal(1,"seed overflow");
                end
            end
        end
        $fclose(f);
        $display("PASS native OPEN actual CPU RTL %0d cases, %0d retires, %0d guarded reads/%0d writes, %0d seed reads/%0d writes, %0d exact seed checks",count,total,reads,writes,ext_reads,ext_writes,checks);
        $finish;
    end
endmodule

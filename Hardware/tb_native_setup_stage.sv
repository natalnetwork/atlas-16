// Protected setup loader -> active snapshot -> native lexer -> indent.
// Actual Hack CPU RTL, synthetic banked memory; no physical HPS/DDR.
`timescale 1ns/1ps
module tb_native_setup_stage;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],bank_a[0:4095],bank_b[0:4095],bundle[0:1791],source[0:1023],classes[0:1023],plan[0:6];
    reg [15:0] bank=16'h4567,oldbank,fail_select;
    reg fail_enable=0,loading=0;
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr==16'h6430 ? bank:
        addr>=16'h7000 ? (bank[13:0]==215?bank_a[addr[11:0]]:bank[13:0]==216?bank_b[addr[11:0]]:16'hxxxx):
        addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,profile,slen,wlen,ilen,ret,load_pc,stage_pc,lex_pc,indent_pc,cycles,total=0,reads=0,writes=0,selects=0,ext_reads=0,ext_writes=0,checks=0,stage_count=0,oldwrites,slot,oldselects;
    reg[15:0] metadata[0:6];
    reg[1023:0] romfile,fixture;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    task run(input integer entry);begin
        ram[13]=entry;rst=1;pulse;rst=0;cycles=0;
        while(pc!==ret&&cycles<500000)begin pulse;cycles=cycles+1;end
        if(pc!==ret)$fatal(1,"timeout entry %d pc %h",entry,pc);
        total=total+cycles;
    end endtask
    task expect_word(input integer a,input reg[15:0] value);begin
        if(ram[a]!==value)$fatal(1,"case %d addr %h actual %h expected %h",i,a,ram[a],value);
        checks=checks+1;
    end endtask
    task stage(input integer wanted,input integer result);begin
        oldbank=bank;oldwrites=ext_writes;
        for(j=0;j<7;j=j+1)metadata[j]=ram[3110+j];
        ram[3117]=wanted;ram[3118]=ret;
        run(stage_pc);
        expect_word(3119,result);expect_word(3140,result==1);
        for(j=0;j<7;j=j+1)expect_word(3110+j,metadata[j]);
        if(result!=3&&bank!==oldbank)$fatal(1,"bank restore failed");
        if(ext_writes!=oldwrites)$fatal(1,"stage wrote external memory");
        for(j=0;j<1024;j=j+1)begin expect_word(7168+j,source[j]);expect_word(9216+j,16'hbeef);end
        expect_word(6514,16'ha55a);expect_word(6515,16'h1234);
        for(j=0;j<7;j=j+1)expect_word(6564+j,16'ha55a);
        stage_count=stage_count+1;
    end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(addr>=16'h7000)begin
                if(!bank[14]||!(bank[13:0]==215||bank[13:0]==216)||addr[11:0]>=n)
                    $fatal(1,"unprotected setup read bank %h addr %h",bank,addr);
                ext_reads=ext_reads+1;
            end else if(!((addr==13||addr==20||addr==44||addr==131||addr==16'h6430)||(addr>=3110&&addr<=3190)||
                          (addr>=4096&&addr<6208)||(addr>=6220&&addr<=6267)||(addr>=6400&&addr<10240)))
                $fatal(1,"invalid read addr %h pc %h",addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(addr==16'h6430)begin
                selects=selects+1;
                if(fail_enable&&dout==fail_select)fail_enable<=0;
                else bank<=dout;
            end else if(addr>=16'h7000)begin
                if(!loading||bank[14]||!(bank[13:0]==215||bank[13:0]==216)||addr[11:0]>=n||
                   (ram[3110]!=0&&bank[13:0]==214+ram[3110]))
                    $fatal(1,"unauthorized external write");
                if(bank[13:0]==215)bank_a[addr[11:0]]<=dout;
                else bank_b[addr[11:0]]<=dout;
                ext_writes=ext_writes+1;
            end else begin
                if(!((addr>=3110&&addr<=3190)||(addr>=4096&&addr<6208)||(addr>=6220&&addr<=6267)||
                     (addr>=6400&&addr<7168)||(addr>=8192&&addr<10240)))
                    $fatal(1,"invalid write addr %h pc %h",addr,pc);
                ram[addr]<=dout;
            end
            writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("ret=%d",ret)||!$value$plusargs("load=%d",load_pc)||
           !$value$plusargs("stage=%d",stage_pc)||!$value$plusargs("lex=%d",lex_pc)||
           !$value$plusargs("indent=%d",indent_pc))$fatal(1,"arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"fixture");
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(j=3110;j<=3190;j=j+1)ram[j]=0;
        for(j=0;j<4096;j=j+1)begin bank_a[j]=16'hdead;bank_b[j]=16'hdead;end
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d",n,profile,slen,wlen,ilen)!=5)$fatal(1,"case");
            for(j=0;j<n;j=j+1)begin if($fscanf(f,"%h",bundle[j])!=1)$fatal(1,"bundle");ram[4096+j]=bundle[j];end
            for(j=0;j<1024;j=j+1)source[j]=16'hdead;
            for(j=0;j<slen;j=j+1)if($fscanf(f,"%h",source[j])!=1)$fatal(1,"source");
            for(j=0;j<slen;j=j+1)if($fscanf(f,"%h",classes[j])!=1)$fatal(1,"classes");
            for(j=0;j<7;j=j+1)if($fscanf(f,"%h",plan[j])!=1)$fatal(1,"plan");
            ram[20]=2;ram[44]=12;ram[131]=n*2;ram[3117]=profile;ram[3118]=ret;
            loading=1;run(load_pc);loading=0;expect_word(3119,1);
            for(j=0;j<1024;j=j+1)begin ram[7168+j]=source[j];ram[9216+j]=16'hbeef;end
            ram[6514]=16'ha55a;ram[6515]=16'h1234;
            for(j=0;j<7;j=j+1)ram[6564+j]=16'ha55a;
            stage((profile+1)%6,2);
            stage(profile,1);
            slot=3111+(ram[3110]-1)*3;
            expect_word(3141,ram[slot]);expect_word(3142,profile);
            expect_word(3143,wlen);expect_word(3144,100);expect_word(3145,ilen);
            for(j=0;j<wlen;j=j+1)expect_word(4096+j,bundle[10+j]);
            for(j=0;j<100;j=j+1)expect_word(6400+j,bundle[10+wlen+j]);
            for(j=0;j<ilen;j=j+1)expect_word(6656+j,bundle[110+wlen+j]);
            for(j=0;j<20;j=j+1)expect_word(6248+j,bundle[110+wlen+ilen+j]);
            ram[6510]=wlen;ram[6511]=100;ram[6512]=slen;ram[6513]=ret;
            run(lex_pc);expect_word(6514,1);expect_word(6515,slen);
            for(j=0;j<slen;j=j+1)expect_word(9216+j,classes[j]);
            ram[6560]=slen;ram[6561]=slen;ram[6562]=ilen;ram[6563]=ret;
            run(indent_pc);for(j=0;j<7;j=j+1)expect_word(6564+j,plan[j]);
        end
        for(j=0;j<1024;j=j+1)ram[9216+j]=16'hbeef;
        ram[6514]=16'ha55a;ram[6515]=16'h1234;
        for(j=0;j<7;j=j+1)ram[6564+j]=16'ha55a;
        fail_enable=1;fail_select=(214+ram[3110])|16'h4000;stage(profile,2);
        if(ram[3110]==1)bank_a[0]=0;else bank_b[0]=0;
        stage(profile,2);
        if(ram[3110]==1)bank_a[0]=bundle[0];else bank_b[0]=bundle[0];
        fail_enable=1;fail_select=bank;stage(profile,3);expect_word(3120,1);
        oldselects=selects;stage(profile,3);if(selects!=oldselects)$fatal(1,"quarantine touched selector");
        $fclose(f);
        $display("PASS native setup stage actual CPU RTL %0d profiles / %0d stage attempts, %0d retires, %0d reads, %0d writes, %0d checks, %0d external reads / %0d writes",count,stage_count,total,reads,writes,checks,ext_reads,ext_writes);
        $finish;
    end
endmodule

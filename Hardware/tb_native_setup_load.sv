// Actual Hack CPU RTL and synthetic two-bank window. No physical DDR.
// Guard write/read permissions, exact inactive publication and restore.
`timescale 1ns/1ps
module tb_native_setup_load;
    reg clk=0,rst=1;
    wire [14:0] pc;
    wire [15:0] addr,dout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],bank_a[0:4095],bank_b[0:4095],input_bundle[0:1791];
    reg [15:0] bank=16'h4567,oldbank,fail_select;
    reg fail_enable=0;
    wire [15:0] insn=rom[pc];
    wire [15:0] din=addr==16'h6430 ? bank:
        addr>=16'h7000 ? (bank[13:0]==215?bank_a[addr[11:0]]:bank[13:0]==216?bank_b[addr[11:0]]:16'hxxxx):
        addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
        .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,count,i,j,n,profile,marker,fs,nbytes,fault,at,status,ret,cycles,total=0,reads=0,writes=0,selects=0,ext_reads=0,ext_writes=0,published=0;
    integer active,inactive,target,oldwrites,oldselects,slot,gen;
    reg[15:0] metadata[0:6];
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    always @(posedge clk)if(!rst)begin
        if(insn[15]&&insn[12])begin
            if(addr>=16'h7000)begin
                if(!bank[14]||!(bank[13:0]==215||bank[13:0]==216)||addr[11:0]>=n)
                    $fatal(1,"unprotected setup read case %0d bank %h addr %h",i,bank,addr);
                ext_reads=ext_reads+1;
            end else if(!((addr==20||addr==44||addr==131||addr==16'h6430)||(addr>=3110&&addr<=3190)||
                          (addr>=4096&&addr<6208)||(addr>=6220&&addr<=6267)||(addr>=6400&&addr<7168)||
                          (addr>=8192&&addr<9984)))
                $fatal(1,"invalid setup load read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(addr==16'h6430)begin
                selects=selects+1;
                if(fail_enable&&dout==fail_select)fail_enable<=0;
                else bank<=dout;
            end else if(addr>=16'h7000)begin
                if(bank[14]||!(bank[13:0]==215||bank[13:0]==216)||addr[11:0]>=n||
                   (ram[3110]!=0&&bank[13:0]==214+ram[3110]))
                    $fatal(1,"unauthorized setup write case %0d bank %h addr %h",i,bank,addr);
                if(bank[13:0]==215)bank_a[addr[11:0]]<=dout^((fault==2&&addr[11:0]==at)?16'd1:16'd0);
                else bank_b[addr[11:0]]<=dout^((fault==2&&addr[11:0]==at)?16'd1:16'd0);
                ext_writes=ext_writes+1;
            end else begin
                if(!((addr>=3110&&addr<=3190)||(addr>=4096&&addr<6208)||(addr>=6220&&addr<=6267)||
                     (addr>=6400&&addr<7168)||(addr>=8192&&addr<9984)))
                    $fatal(1,"invalid setup load write case %0d addr %h pc %h",i,addr,pc);
                // Metadata commit is permitted only with old bank restored,
                // all inactive words written and full protected readback.
                if(addr==3110&&(status!=1||bank!==oldbank||ext_writes-oldwrites!=n))
                    $fatal(1,"premature setup selector publication case %0d",i);
                ram[addr]<=dout;
            end
            writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("return_pc=%d",ret))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(j=3110;j<=3190;j=j+1)ram[j]=0;
        for(j=0;j<4096;j=j+1)begin bank_a[j]=16'hdead;bank_b[j]=16'hdead;end
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d %d %d %d",n,profile,marker,fs,nbytes,fault,at,status)!=8)$fatal(1,"bad case");
            for(j=0;j<n;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad bundle");input_bundle[j]=wordval;ram[4096+j]=wordval;end
            for(j=0;j<7;j=j+1)metadata[j]=ram[3110+j];
            active=metadata[0];inactive=active==1?2:1;target=214+inactive;oldbank=bank;oldwrites=ext_writes;oldselects=selects;
            fail_enable=fault==1||fault==3||fault==4;
            fail_select=fault==1?16'(target):fault==3?16'(target)|16'h4000:oldbank;
            ram[20]=marker;ram[44]=fs;ram[131]=nbytes;ram[3117]=profile;ram[3118]=ret;ram[3119]=0;ram[3140]=1;
            rst=1;pulse;rst=0;cycles=0;
            while(pc!==ret&&cycles<500000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||ram[3119]!==16'(status))$fatal(1,"setup case %0d status %h expected %h",i,ram[3119],status);
            if(ram[3140]!==0)$fatal(1,"stale setup readiness survived load");
            if(status!=3&&bank!==oldbank)$fatal(1,"setup bank not restored case %0d",i);
            if(status==1)begin
                slot=3111+(inactive-1)*3;gen=active==0?0:metadata[1+(active-1)*3];
                if(ram[3110]!==16'(inactive)||ram[slot]!==16'(gen+1)||ram[slot+1]!==16'(profile)||ram[slot+2]!==16'(n)||ext_writes-oldwrites!=n)
                    $fatal(1,"setup metadata mismatch case %0d",i);
                for(j=0;j<n;j=j+1)begin
                    if((inactive==1?bank_a[j]:bank_b[j])!==input_bundle[j])$fatal(1,"setup exact bundle mismatch case %0d word %0d",i,j);
                    published=published+1;
                end
            end else begin
                for(j=0;j<7;j=j+1)if(ram[3110+j]!==metadata[j])$fatal(1,"changed active metadata on failure case %0d",i);
                if(fault==0&&ext_writes!=oldwrites)$fatal(1,"invalid setup wrote bank case %0d",i);
                if(status==3&&ram[3120]!==1)$fatal(1,"missing sticky quarantine");
                if(status==3&&fault==0&&selects!=oldselects)$fatal(1,"quarantined setup touched selector");
            end
            total=total+cycles;
        end
        $fclose(f);
        $display("PASS native setup loader actual CPU RTL %0d cases, %0d retires, %0d guarded reads, %0d writes, %0d external reads / %0d writes, %0d selectors, %0d published words",count,total,reads,writes,ext_reads,ext_writes,selects,published);
        $finish;
    end
endmodule

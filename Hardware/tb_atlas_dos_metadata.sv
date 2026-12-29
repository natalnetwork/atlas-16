// Co-resident directory parser and DOS1a iterator fixture on actual Hack CPU.
// Read-only mocked sector HAL; no physical media, MMIO or production ABI.
`timescale 1ns/1ps
module tb_atlas_dos_metadata;
    reg clk=0,rst=1,mounting=0;
    wire [14:0] pc;
    wire [15:0] addr,dataout;
    wire we;
    reg [15:0] rom[0:32767],ram[0:16383],cache[0:2303],request[0:24],want[0:16];
    reg [15:0] header[0:4],original[0:4095],altered[0:4095],crc[0:31];
    wire [15:0] insn=rom[pc];
    wire [15:0] datain=addr<16384?ram[addr]:16'hxxxx;
    hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(datain),
        .mem_out(dataout),.mem_addr(addr),.mem_write(we),.pc(pc));
    integer f,n,i,j,k,s,rc,calls,total_calls,total_sectors,total_retires,cycles,scans,dir_sectors,
        entry,reads,media_mode,patch_addr,patch_value,yield_pc,return_pc;
    reg [1023:0] fixture,romfile;
    task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
    task start(input integer which);
        begin ram[249]=which;rst=1;pulse;rst=0;end
    endtask
    always @(posedge clk) if(!rst)begin
        if(insn[15]&&insn[12]&&!((addr>=20&&addr<=245)||(addr>=249&&addr<=416)||
            (addr>=1000&&addr<1090)||(addr>=1200&&addr<1328)||(addr>=3840&&addr<4096)||(addr>=6912&&addr<9216)))
            $fatal(1,"unexpected read %d pc %d",addr,pc);
        if(we)begin
            if(!((addr>=20&&addr<=245)||(addr>=250&&addr<=416)||
                (addr>=1000&&addr<1090)||(addr>=1200&&addr<1328)||(addr>=6912&&addr<9216)))
                $fatal(1,"unexpected write %d pc %d",addr,pc);
            if(!mounting&&((addr>=6912&&addr<9216)||(addr>=320&&addr<352)))
                $fatal(1,"immutable mounted snapshot written by probe");
            if(addr==400&&dataout!=0)begin
                if(dataout!==want[0])$fatal(1,"wrong published status");
                for(integer q=1;q<17;q=q+1)if(ram[400+q]!==want[q])$fatal(1,"status published before complete payload word %d",q);
            end
            ram[addr]<=dataout;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
            !$value$plusargs("yield=%d",yield_pc)||!$value$plusargs("return=%d",return_pc))$fatal(1,"args");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
        total_retires=0;total_calls=0;total_sectors=0;
        for(i=0;i<n;i=i+1)begin
            for(j=0;j<16384;j=j+1)ram[j]=0;
            if($fscanf(f,"%d %d",dir_sectors,calls)!=2||dir_sectors<1||dir_sectors>16||calls<1)$fatal(1,"header");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",header[j])!=1)$fatal(1,"FS header");
            for(j=0;j<dir_sectors*256;j=j+1)if($fscanf(f,"%h",original[j])!=1)$fatal(1,"directory");
            for(j=0;j<dir_sectors*2;j=j+1)if($fscanf(f,"%h",crc[j])!=1)$fatal(1,"CRC");
            for(k=0;k<calls;k=k+1)begin
                rc=$fscanf(f,"%d %d %d %d %d",entry,reads,media_mode,patch_addr,patch_value);
                if(rc!=5||reads<0||reads>16||media_mode<0||media_mode>2)$fatal(1,"call fixture");
                for(j=0;j<25;j=j+1)begin
                    if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");
                    ram[1000+j]=request[j];
                end
                for(j=0;j<17;j=j+1)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"expected");
                if(media_mode==1)for(j=0;j<dir_sectors*256;j=j+1)if($fscanf(f,"%h",altered[j])!=1)$fatal(1,"altered directory");
                mounting=(entry==1);
                if(mounting)begin
                    ram[44]=2;ram[20]=2;ram[27]=0;ram[31]=2;
                    for(j=0;j<5;j=j+1)ram[45+j]=header[j];
                end
                if(patch_addr!=0)ram[patch_addr]=ram[patch_addr]^patch_value;
                for(j=0;j<2304;j=j+1)cache[j]=ram[6912+j];
                scans=0;start(entry);
                while(pc!==return_pc)begin
                    cycles=0;
                    while(pc!==yield_pc&&pc!==return_pc&&cycles<2000000)begin pulse;cycles=cycles+1;end
                    if(pc!==yield_pc&&pc!==return_pc)$fatal(1,"timeout case %d call %d pc %d",i,k,pc);
                    total_retires=total_retires+cycles;
                    if(pc===yield_pc)begin
                        for(j=0;j<17;j=j+1)if(ram[400+j]!==0)$fatal(1,"premature result");
                        scans=scans+1;
                        if(scans>16||ram[27]!==1||ram[28]!==scans||ram[29]!==0||ram[30]!==0)
                            $fatal(1,"unexpected sector request %d %d",scans,ram[28]);
                        ram[27]=0;
                        if(media_mode==2)ram[31]=4;
                        else begin
                            ram[31]=2;
                            for(j=0;j<256;j=j+1)
                                ram[3840+j]=media_mode==1?altered[(scans-1)*256+j]:original[(scans-1)*256+j];
                        end
                        for(j=0;j<25;j=j+1)ram[1000+j]=16'hdead;
                        start(3);
                    end
                end
                if(scans!=reads)$fatal(1,"scan count case %d call %d expected %d actual %d",i,k,reads,scans);
                for(j=0;j<17;j=j+1)
                    if(ram[400+j]!==want[j])$fatal(1,"output case %d call %d word %d expected %h actual %h",i,k,j,want[j],ram[400+j]);
                if(want[0]==1&&want[3]!=0)begin
                    if(ram[44]!==9)$fatal(1,"raw lookup status");
                    for(j=0;j<5;j=j+1)if(ram[110+j]!==want[12+j])$fatal(1,"raw metadata mismatch");
                end else begin
                    if(ram[44]===9)$fatal(1,"stale raw lookup status");
                    for(j=0;j<5;j=j+1)if(ram[110+j]!==0)$fatal(1,"stale raw metadata");
                end
                if(!mounting)for(j=0;j<2304;j=j+1)if(ram[6912+j]!==cache[j])$fatal(1,"cache changed");
                if(mounting&&want[0]==1)begin
                    if(ram[245]!==header[2])$fatal(1,"validated count");
                    for(j=0;j<header[2];j=j+1)for(s=0;s<9;s=s+1)
                        if(ram[6912+9*j+s]!==original[16*j+1+s])$fatal(1,"actual cache content");
                    for(j=0;j<dir_sectors*2;j=j+1)if(ram[320+j]!==crc[j])$fatal(1,"wrong independent CRC");
                end
                if(want[0]==10)begin
                    if(ram[245]!==0||ram[1041]!==0)$fatal(1,"corrupt mount retained");
                    for(j=1200;j<1328;j=j+32)if(ram[j]!==0)$fatal(1,"corrupt handles retained");
                end
                total_calls=total_calls+1;total_sectors=total_sectors+scans;
            end
        end
        $display("PASS AtlasDOS native metadata CPU RTL %0d calls, %0d directory sectors, %0d retired instructions",total_calls,total_sectors,total_retires);
        $finish;
    end
endmodule

// DOS1d3a: actual synchronous CPU, unchanged storage MMIO/transport,
// native storage.asm HAL, actual bank bridge/window. Host and external
// DDR-like bank are bounded offline fixtures; no physical media.
`timescale 1ns/1ps
module tb_atlas_dos_file_data;
    localparam OP=3530,OUT=3540,STATE=3545,HW=3546,BUSY=3562,LEASE=3250;
    logic clk=0,rst=1,cpu_rst=1;
    wire [14:0] pc;
    wire [15:0] inst,addr,alu,bank_data,storage_data;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se;wire [15:0] qa,qd,sd;
    wire mv,mr,mw,rv,rr,re;wire [25:0] ma;wire [15:0] md;
    reg [15:0] localram[0:16383],external[0:4095],payload[0:2047],h[0:4],meta[0:4];
    wire storage_sel=addr>=16'h6480&&addr<=16'h6486;
    wire [15:0] local_data=addr<16384?localram[addr]:storage_sel?storage_data:16'hxxxx;
    reg pending=0,saved_write,saved_error,rv_q=0,re_q=0;
    reg [15:0] rd_q=0,saved_data;reg [25:0] saved_addr;
    reg hwr=0;reg [3:0] ha=0;reg [31:0] hd=0;wire [31:0] hr;
    integer delay_count=0,clocks=0,checks=0,reads=0,writes=0,retired=0,host_sectors=0,hal_words=0;
    integer f,n,i,j,k,s,rc,mode,size,expected_status,expected_sectors,payload_words,entry,return_pc,yield_pc,trap_pc,hal_entry,hal_return;
    integer count,steps,base_writes,base_reads,base_hal,base_retires,valid_bytes,index;
    reg [15:0] wordval;reg [31:0] id;
    reg flip=0,inject=0,write_damage=0,flip_commit=0;
    reg [1023:0] romfile,fixture;
    hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),.hold(hold),
        .instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),
        .mem_write(legacy_we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
        .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_return_request(1'b0));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
        .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
        .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
        .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
    atlas_sector_mmio storage(.clk(clk),.rst(rst),.cpu_write(legacy_we&&!owned&&storage_sel),.cpu_offset(addr[3:0]),.cpu_wdata(alu),.cpu_rdata(storage_data),
        .hps_write(hwr),.hps_offset(ha),.hps_wdata(hd),.hps_rdata(hr));
    assign mr=!pending&&!rv_q&&clocks%3!=0;
    assign rv=rv_q;assign re=re_q;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s case %d mode %d pc %h state %d out %d sector %d",msg,i,mode,pc,localram[STATE],localram[OUT],count);end
    endtask
    task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
    task start(input integer at_pc);
        begin ck(!hold&&!pending&&!rv_q,"quiescent entry");cpu.reg_pc=at_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end
    endtask
    task run(input bit hal);
        begin
            steps=0;
            while((hal?pc!==hal_return:(pc!==return_pc&&pc!==yield_pc&&pc!==trap_pc))&&!fault&&steps<500000)begin pulse;steps=steps+1;end
            ck(steps<500000,"bounded run");
            if(hal)ck(pc==hal_return&&!fault,"HAL fixed continuation");
        end
    endtask
    task call(input integer op,owner,token,ix);
        begin
            localram[OP]=op;localram[OP+1]=owner;localram[OP+2]=token;localram[OP+3]=ix;
            start(entry);run(0);
            if(!fault)begin
                ck(pc==return_pc||pc==yield_pc,"fixed data continuation");
                ck(window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"selectors restored");
                if(pc==yield_pc)for(integer z=0;z<5;z=z+1)ck(localram[OUT+z]==0,"no output while owned");
            end
        end
    endtask
    task host_write(input [3:0] a,input [31:0] v);
        begin ha=a;hd=v;hwr=1;pulse;hwr=0;pulse;end
    endtask
    task host_read(input [3:0] a,input [31:0] v);
        begin ha=a;#1;ck(hr===v,"exact host response");end
    endtask
    task host_sector;
        begin
            ck(count<8,"bounded sector count");
            ha=0;#1;ck(hr==32'h25,"only read, valid queued request");
            host_read(1,32'h12345678);
            host_read(3,{16'b0,meta[0]}+count);
            ha=2;#1;id=hr;ck(id==count+1,"one fresh sector token");
            host_write(5,id);host_write(6,1);host_read(0,32'h24);
            if(mode==2)host_write(6,32'h5503);
            else begin
                for(integer z=0;z<(mode==6?255:256);z=z+1)begin
                    host_write(7,z);host_write(8,{16'b0,payload[count*256+z]});
                end
                host_write(6,2);
            end
            count=count+1;host_sectors=host_sectors+1;
        end
    endtask
    task drain;
        integer loops;
        begin
            loops=0;
            while((localram[27]!=0||localram[33]!=0||localram[31]==1)&&loops<1000)begin
                start(hal_entry);run(1);ha=0;#1;
                if(hr[0])begin
                    if(mode==14)begin
                        ck(count==0&&hr==32'h25,"timeout queued read");
                        host_read(3,{16'b0,meta[0]});
                        count=count+1;host_sectors=host_sectors+1;
                        localram[21]=localram[35]+16'd1000;
                    end else host_sector();
                end
                loops=loops+1;
            end
            ck(loops<1000&&localram[27]==0&&localram[33]==0&&localram[31]!=1,"HAL fully drained");
            ha=0;#1;ck(hr==32'h20,"transport idle and armed");
        end
    endtask
    always @(posedge clk)begin
        clocks<=clocks+1;
        if(rst)begin pending<=0;rv_q<=0;rd_q<=0;re_q<=0;end
        else begin
            if(mv&&mr)begin
                ck(ma[25:12]==219&&ma[11:0]<2048,"candidate exact bounded bank");
                ck(mw?(!window.write_protect&&localram[STATE]==1):(window.write_protect&&(localram[STATE]==1||localram[STATE]==2)),"exclusive stage / protected read");
                if(!mw&&flip&&ma[11:0]==5)begin flip<=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;end
                pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;saved_error<=inject&&mw&&ma[11:0]==4;
                delay_count<=2+clocks%3;
                if(mw)writes<=writes+1;else reads<=reads+1;
            end
            if(pending)begin
                if(delay_count>0)delay_count<=delay_count-1;
                else begin
                    pending<=0;rv_q<=1;re_q<=saved_error;rd_q<=external[saved_addr[11:0]];
                    if(saved_write&&!saved_error)external[saved_addr[11:0]]<=saved_data^(write_damage&&saved_addr[11:0]==4?16'd1:16'd0);
                end
            end
            if(rv&&rr)rv_q<=0;
        end
        if(!rst&&!cpu_rst)begin
            if(retire)begin
                retired<=retired+1;
                if(ri&&!owned&&addr<16384)
                    ck(addr==20||addr>=21&&addr<=42||addr>=45&&addr<=49||addr>=LEASE&&addr<LEASE+5||addr>=OP&&addr<3574||addr>=3840&&addr<4096,"private bounded RAM read");
                if(ri&&!owned&&addr==16'h6485)hal_words<=hal_words+1;
            end
            if(hold)ck(!retire&&!legacy_we,"no retirement while bank held");
            if(qv&&qr&&qw&&qa[15:12]==7)ck(!window.write_protect&&localram[STATE]==1,"no attempted WP stage write");
            if(qv&&qr&&qw&&qa==16'h6430)ck(qd==219||qd==16'h40db||qd==16'h4567,"selector allowlist");
            if(legacy_we&&!owned)begin
                if(addr<16384)begin
                    ck((addr>=27&&addr<=42)||(addr>=OUT&&addr<3574)||(addr>=3840&&addr<4096),"bounded RAM write no legacy file/result");
                    if(addr==OUT&&alu!=0)begin
                        ck(localram[STATE]!=1&&!localram[BUSY]&&window.bank_index==14'h567&&window.write_protect,"status only after bank restore and no pending");
                        if(alu!=1)for(integer z=1;z<5;z=z+1)ck(localram[OUT+z]==0,"no stale private results on fault");
                    end
                    if(flip_commit&&addr==OUT+2&&alu!=0)begin
                        flip_commit<=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;
                    end
                    localram[addr]<=alu;
                end else begin
                    ck(storage_sel,"only actual storage MMIO");
                    if(addr==16'h6480)ck(alu==2||alu==0||alu==4,"no media-write or prepare command");
                    ck(addr!=16'h6485,"never write sector data");
                end
            end
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("entry=%d",entry)||!$value$plusargs("return=%d",return_pc)||!$value$plusargs("yield=%d",yield_pc)||
           !$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("halentry=%d",hal_entry)||!$value$plusargs("halreturn=%d",hal_return))$fatal(1,"args");
        $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
        for(i=0;i<n;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d",mode,size,expected_status,expected_sectors,payload_words)!=5)$fatal(1,"header");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",h[j])!=1)$fatal(1,"header");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",meta[j])!=1)$fatal(1,"metadata");
            for(j=0;j<payload_words;j=j+1)if($fscanf(f,"%h",payload[j])!=1)$fatal(1,"payload");
            rst=1;cpu_rst=1;pulse;rst=0;pulse;cpu_rst=0;
            for(j=0;j<16384;j=j+1)localram[j]=0;
            for(j=0;j<4096;j=j+1)external[j]=16'hbeef;
            for(j=4096;j<6144;j=j+1)localram[j]=16'habcd;
            localram[44]=8;localram[131]=16'h1234;for(j=110;j<115;j=j+1)localram[j]=16'hface;
            window.bank_index=14'h567;window.write_protect=1;
            localram[LEASE]=16'h1234;localram[LEASE+1]=16'h5678;localram[LEASE+2]=16'h9abc;localram[LEASE+3]=16'hdef0;localram[LEASE+4]=1;
            localram[20]=2;localram[31]=2;localram[3539]=1;
            for(j=0;j<5;j=j+1)begin localram[45+j]=h[j];localram[3534+j]=meta[j];end
            count=0;flip=mode==5;write_damage=mode==4;inject=mode==7;flip_commit=mode==15;
            base_writes=writes;base_reads=reads;base_hal=hal_words;base_retires=retired;
            // Host fixture uses actual tokenized HPS register port only.
            // CPU remains reset/parked during transport arm.
            cpu_rst=1;host_write(4,32'h12345678);host_write(6,0);host_read(0,32'h20);cpu_rst=0;
            if(mode==11)localram[3539]=0;
            if(mode==12)localram[HW]=16'hffff;
            if(mode==13)localram[27]=1;
            call(1,7,0,0);
            while(pc==yield_pc&&!fault)begin
                ck(localram[STATE]==1,"building state");
                call(3,7,1,0);ck(pc==yield_pc,"competing query cannot publish");
                drain();
                if(mode==3)localram[LEASE+3]^=1;
                call(2,999,0,65535);
            end
            ck(count==expected_sectors,"exact sector count");
            if(mode==7)begin
                ck(fault&&localram[OUT]==0,"actual backend fault fail-stop no publication");
            end else begin
                ck(!fault&&pc==return_pc&&localram[OUT]==expected_status,"exact final status");
                if(expected_status==1)begin
                    ck(localram[OUT+1]==1&&localram[OUT+2]==size&&localram[STATE]==2,"completed handle and length");
                    ck(writes-base_writes==payload_words&&reads-base_reads==payload_words,"exact stage/readback words");
                    for(j=0;j<payload_words;j=j+1)ck(external[j]===payload[j],"exact staged word");
                    for(j=payload_words;j<4096;j=j+1)ck(external[j]===16'hbeef,"stage outside extent unchanged");
                    call(3,8,1,0);ck(localram[OUT]==5,"wrong owner");
                    call(3,7,0,0);ck(localram[OUT]==5,"wrong token");
                    if(size>0)begin
                        index=(size-1)/2;valid_bytes=size-index*2;
                        call(3,7,1,index);
                        ck(localram[OUT]==1&&localram[OUT+1]==1&&localram[OUT+2]==size&&localram[OUT+3]==payload[index]&&localram[OUT+4]==valid_bytes,"last word exact");
                        call(3,7,1,0);ck(localram[OUT]==1&&localram[OUT+3]==payload[0],"first word exact");
                    end
                    call(3,7,1,(size+1)/2);ck(localram[OUT]==9,"past end rejected");
                    call(3,7,1,65535);ck(localram[OUT]==9,"negative word index rejected");
                    call(4,7,1,0);ck(localram[OUT]==1&&localram[STATE]==0,"close");
                    call(3,7,1,0);ck(localram[OUT]==5,"closed token rejected");
                end else begin
                    for(j=1;j<5;j=j+1)ck(localram[OUT+j]==0,"fault output cleared");
                    if(expected_status==10||expected_status==13)ck(localram[STATE]==0,"revokes file");
                end
            end
            ck(localram[44]==8&&localram[131]==16'h1234,"unchanged raw legacy status");
            for(j=110;j<115;j=j+1)ck(localram[j]==16'hface,"unchanged raw metadata");
            for(j=4096;j<6144;j=j+1)ck(localram[j]==16'habcd,"unchanged old file buffer");
            $display("case %0d bytes=%0d mode=%0d sectors=%0d retires=%0d",i,size,mode,count,retired-base_retires);
        end
        $display("PASS %0d actual CPU/HAL/sector transport file scenarios, %0d checks, %0d requests, %0d indexed reads, %0d retires, %0d stage writes, %0d WP reads",n,checks,host_sectors,hal_words,retired,writes,reads);$finish;
    end
endmodule

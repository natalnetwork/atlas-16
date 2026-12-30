// DOS1d3b: actual CPU, overlay, bank adapter, native file HAL and
// real sector MMIO/transport. Directory sectors are fixture-supplied;
// file sectors use tokenized HPS port. Offline, no physical board.
`timescale 1ns/1ps
module tb_atlas_dos_file_integration;
    logic clk=0,rst=1,cpu_rst=1,host_hold=1;
    logic [4:0] cmd=0;
    logic [2:0] pages_to_load=4;
    logic [15:0] load_addr=0,load_data=0;
    wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
    wire [15:0] written,verified,selector,inst,addr,alu,bank_data;
    wire [2:0] published;
    wire [1:0] selected;
    wire [14:0] pc;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
    wire [15:0] qa,qd,sd,md;
    wire [25:0] ma;
    reg [15:0] expected[0:57343],localram[0:16383],external[0:4095],expected_bank[0:4095];
    reg [15:0] media[0:4095],h[0:4],query[0:8],meta[0:4];
    reg [1023:0] romfile,fixture;
    reg pending=0,saved_write,rv_q=0,read_error=0,saved_error=0;
    reg [15:0] rd_q=0,saved_data;
    reg [25:0] saved_addr;
    integer delay_count=0,clocks=0,reads=0,writes=0,retired=0,checks=0,irq_count=0,irq_returns=0;
    integer irq_goal=0,irq_start=0,irq_phase=0;
    integer f,n,i,j,c,sel,mode,sectors,count,steps,scans=0,prewrites,prereads,expect_status,expect_stage;
    integer dir_begin,dir_wait,lookup_begin,header_begin,console_pc,fail_pc,fatal_pc,trap_pc,timer_pc,cold_done,entry_pc;
    integer bad_write=-1,flip_read=-1,missing_page=0;
    localparam STATE=3521,COUNT=3522,BUSY=3526,LEASE=3250;
    localparam QREQ=3300,QOUT=3230,QINDEX=3329,QHW=3340,QMOUNT=3341,QCOUNT=3342,QSLOTS=3390;
    reg querying=0,inject_error=0,flip_commit=0;
    reg [15:0] qwant[0:16],qlegacy[0:9215];
    integer qentry,qreturn,qcommits=0,qcalls=0,qreads=0,qfaults=0,qcase_count=0;
    integer owner_profile=0,oissue,oissued,orevoke,orevoked,ostop;
    localparam OACTIVE=3610,OHIGH=3611,OARM=3615;
    localparam FREQ=3530,FOUT=3540,FSTATE=3545,FHW=3546,FBUSY=3562,TICKET=3577;
    reg file_calling=0,hal_calling=0,storage_reset=1,hwr=0;
    reg [3:0] ha=0;reg [31:0] hd=0;wire [31:0] hr;wire [15:0] storage_data;
    wire storage_sel=addr>=16'h6480&&addr<=16'h6486;
    wire [15:0] local_data=addr<16384?localram[addr]:(addr==16'h64a0 ? selector:storage_sel?storage_data:16'd0);
    reg [15:0] data_bank[0:4095],payload[0:2047],fwant[0:4];
    integer fentry,freturn,halentry,fsentry,file_sectors=0,halreads=0,filereads=0,filewrites=0,fcalls=0,faults=0;
    integer bytes_count,expected_file_status,expected_sectors,payload_words,sector_no,base_fw,base_fr,base_hr,base_meta;
    reg payload_flip=0,commit_flip=0,write_damage=0,bank_error=0,allow_fault=0;
    atlas_sector_mmio storage(.clk(clk),.rst(rst|storage_reset),.cpu_write(legacy_we&&!owned&&storage_sel),.cpu_offset(addr[3:0]),.cpu_wdata(alu),.cpu_rdata(storage_data),.hps_write(hwr),.hps_offset(ha),.hps_wdata(hd),.hps_rdata(hr));
    wire irq_forward,irq_accept,irq_return_commit,irq_context;
    wire irq_req=!cpu_rst&&!blocked&&irq_count<irq_goal&&!irq_context&&
        localram[BUSY]==1&&((irq_phase==0&&pc<15'h6000&&selected!=3)||(irq_phase==1&&pc>=15'h6000&&selected==3));
    wire irq_return=legacy_we&&addr==16'd25717&&alu==1;
    atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),
        .hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(pages_to_load),
        .load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),
        .load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),
        .written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),
        .pc(pc),.instruction(inst),.selector_write(legacy_we&&addr==16'h64a0),.selector_wdata(alu),
        .selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),
        .irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
        .clk(clk),.rst(blocked|cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),
        .mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),
        .mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
        .irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),
        .irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
        .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),
        .hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
        .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
        .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),
        .cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
        .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
    assign mr=!pending&&!rv_q&&clocks%3!=0;
    assign rv=rv_q;assign re=read_error;
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s case=%0d mode=%0d pc=%h sel=%d bank=%h",msg,i,mode,pc,selected,{window.write_protect,window.bank_index});end
    endtask
    task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
    task command(input [4:0] command_code,input [15:0] a,d);
        begin cmd=command_code;load_addr=a;load_data=d;pulse;end
    endtask
    task load(input integer np);
        integer total;
        begin
            host_hold=1;cpu_rst=1;pages_to_load=np;total=24576+8192*np;
            command(1,0,0);
            for(integer k=0;k<total;k=k+1)begin command(2,k,expected[k]);ck(written==k+1&&!ready,"write");end
            for(integer k=0;k<total;k=k+1)begin command(4,k,expected[k]);ck(pending_verify,"verify latency");
                command(0,0,0);ck(verified==k+1&&!pending_verify&&!ready,"verify");end
            command(8,0,0);ck(ready&&blocked&&published==np&&!load_fault,"publish");
            cmd=0;host_hold=0;cpu_rst=0;
        end
    endtask
    task start(input integer entry,input [15:0] dval);
        begin
            // Explicit test-only processor-state placement. The entire
            // immutable instruction image, fetch and subsequent execution
            // remain actual RTL; no parser code or return PCs are patched.
            ck(!hold&&!pending&&!rv_q&&!irq_context,"fixture entry boundary");
            cpu.reg_pc=entry;cpu.reg_d=dval;cpu.reg_a=0;cpu.execute_phase=0;
        end
    endtask
    task run(input integer target);
        begin
            steps=0;
            while(pc!==target&&pc!==fail_pc&&pc!==trap_pc&&!fault&&steps<5000000)begin pulse;steps=steps+1;end
            ck(steps<5000000&&(!fault||allow_fault),"bounded parser / gate");
            if(allow_fault&&fault)ck(localram[FOUT]==0,"no output after adapter fail-stop");
            else if(missing_page)ck(pc==fail_pc&&sel_fault,"missing fourth page traps");
            else ck(pc==target&&!sel_fault&&!irq_fault&&!load_fault,"expected parser yield");
        end
    endtask
    always @(posedge clk)begin
        clocks<=clocks+1;
        if(rst)begin pending<=0;rv_q<=0;read_error<=0;saved_error<=0;end
        else begin
            if(mv&&mr)begin
                if(file_calling&&ma[25:12]==219)begin
                    ck(ma[11:0]<2048,"file bank bounded");
                    if(localram[FSTATE]==2)ck(!mw&&ma[11:0]==localram[FREQ+3],"fetch exact requested word index");
                    else ck(ma[11:8]==localram[3550]-localram[3554],"stage exact sector offset");
                    ck(mw?(!window.write_protect&&localram[FSTATE]==1):(window.write_protect&&(localram[FSTATE]==1||localram[FSTATE]==2)),"file bank stage or protected read");
                    if(mw)filewrites<=filewrites+1;else filereads<=filereads+1;
                    if(!mw&&payload_flip&&ma[11:0]==4)begin payload_flip=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;end
                end else if(querying||file_calling)begin
                    ck(ma[25:12]==218&&localram[STATE]==2&&!mw&&window.write_protect,"exclusive protected query bank");
                    ck(localram[QINDEX]<localram[COUNT]&&ma[11:4]==localram[QINDEX],"exact query index");
                    qreads<=qreads+1;
                end else begin
                    ck(ma[25:12]==218&&localram[STATE]==1,"exclusive staged bank");
                    ck((mw&&!window.write_protect)||(!mw&&window.write_protect),"protected readback");
                    ck(localram[245]>0&&ma[11:4]==localram[245]-1,"exact record index");
                end
                saved_error<=(querying&&inject_error&&!mw&&ma[11:0]==5)||(file_calling&&ma[25:12]==219&&mw&&bank_error&&ma[11:0]==4);
                if(!mw&&ma[11:0]==flip_read)begin flip_read=-1;localram[LEASE+3]<=localram[LEASE+3]^16'd1;end
                pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;delay_count<=2+clocks%3;
                if(mw)writes<=writes+1;else reads<=reads+1;
            end
            if(pending)begin
                if(delay_count>0)delay_count<=delay_count-1;
                else begin pending<=0;rv_q<=1;rd_q<=saved_addr[25:12]==219?data_bank[saved_addr[11:0]]:external[saved_addr[11:0]];read_error<=saved_error;
                    if(saved_write&&!saved_error)begin
                        if(saved_addr[25:12]==219)data_bank[saved_addr[11:0]]<=saved_data^(write_damage&&saved_addr[11:0]==4?16'd1:16'd0);
                        else external[saved_addr[11:0]]<=saved_data^(saved_addr[11:0]==bad_write?16'd1:16'd0);
                    end end
            end
            if(rv&&rr)begin rv_q<=0;read_error<=0;end
        end
        if(!rst&&!cpu_rst&&!blocked)begin
            if(retire)begin
                retired<=retired+1;
                ck(inst===expected[pc+(pc>=15'h6000 ? 8192*selected:0)],"exact linked instruction");
                if(pc>=15'h6000)ck(selected==3&&localram[BUSY]==1,"fourth page bound to gate");
                if(legacy_we&&addr==16'h64a0)ck(pc<15'h6000&&!irq_context,"selector only common foreground");
                if((querying||file_calling)&&ri&&!owned&&addr<16384)
                    ck((addr>=3200&&addr<=3577)||(addr>=6912&&addr<9216)||addr==20||(addr>=45&&addr<=49)||addr==245||addr==9998||(owner_profile&&(addr>=OACTIVE&&addr<=OARM||addr==155||addr==2785||addr==2805))||(file_calling&&((addr>=27&&addr<=33)||addr==43||(addr>=3840&&addr<4096)))||(irq_context&&(addr==21||addr==22)),"reader bounded local read");
            end
            if(retire&&ri&&!owned&&addr==16'h6485)halreads<=halreads+1;
            if(hold)ck(!retire&&!legacy_we,"no retirement during bank hold");
            if(qv&&qr&&qw&&qa[15:12]==7&&file_calling)
                ck(!window.write_protect&&window.bank_index==219&&localram[FSTATE]==1,"no protected/foreign file write");
            if(irq_accept)begin irq_count<=irq_count+1;irq_phase<=1-irq_phase;end
            if(irq_return_commit)irq_returns<=irq_returns+1;
            if(legacy_we&&!owned)begin
                if(addr<16384)begin
                    if(addr==STATE&&alu==2)ck(localram[COUNT]==localram[245]&&localram[245]==localram[47],"status last after all entries");
                    if(querying)begin
                        ck((addr>=3200&&addr<=3577)||addr==9998||(irq_context&&(addr==21||addr==22)),"reader bounded local write");
                        ck((!(addr>=QREQ&&addr<QREQ+25)||(owner_profile&&addr==QREQ+1&&alu==localram[OACTIVE]))&&!(addr>=LEASE&&addr<LEASE+5),"reader only stamps trusted owner, never lease/request payload");
                        if(addr==QOUT&&alu!=0)begin
                            ck(alu==qwant[0],"query status exact");
                            for(integer z=1;z<17;z=z+1)ck(localram[QOUT+z]==qwant[z],"query status-last exact result");
                            qcommits<=qcommits+1;
                        end
                        if(flip_commit&&addr==QOUT+16&&localram[QOUT+3]!=0)begin
                            flip_commit=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;
                        end
                    end
                    if(file_calling)begin
                        ck((addr>=3200&&addr<=3577)||addr==9998||addr>=27&&addr<=30||(irq_context&&(addr==21||addr==22)),"file bounded RAM write");
                        ck((!(addr>=FREQ&&addr<FREQ+4)||(owner_profile&&addr==FREQ+1&&alu==localram[OACTIVE]))&&!(addr>=LEASE&&addr<LEASE+5),"file only stamps trusted owner, never lease/request payload");
                        if(addr==FOUT&&alu!=0)begin
                            ck(localram[FSTATE]!=1&&localram[FBUSY]==0&&window.bank_index==14'h567&&window.write_protect,"file status after restore");
                            if(alu!=1)for(integer z=1;z<5;z=z+1)ck(localram[FOUT+z]==0,"file error status only");
                            else if(localram[FREQ]==1||localram[FREQ]==2)
                                ck(localram[FOUT+1]==1&&localram[FOUT+2]==bytes_count&&localram[FOUT+3]==0&&localram[FOUT+4]==0&&localram[FSTATE]==2,"open status last with exact token/size");
                            else if(localram[FREQ]==3)
                                ck(localram[FOUT+1]==1&&localram[FOUT+2]==bytes_count&&localram[FOUT+3]==payload[localram[FREQ+3]]&&localram[FOUT+4]==((bytes_count==2*localram[FREQ+3]+1)?1:2),"fetch status last with exact word/valid bytes");
                            else for(integer z=1;z<5;z=z+1)ck(localram[FOUT+z]==0,"close status only");
                        end
                        if(commit_flip&&addr==FOUT+2&&alu!=0)begin commit_flip=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;end
                    end
                    if(addr>=LEASE&&addr<LEASE+5&&pc>=15'h6000)$fatal(1,"capture overwrote trusted lease");
                    localram[addr]<=alu;
                end else begin
                    ck(addr==16'h64a0||addr==16'd25635||addr==16'd25715||addr==16'd25717||(hal_calling&&storage_sel),"unexpected MMIO write");
                    if(storage_sel)begin ck(hal_calling,"storage write only from actual HAL");if(addr==16'h6480)ck(alu==2||alu==0||alu==4,"no media-write/prepare");ck(addr!=16'h6485,"CPU never writes sector data");end
                end
            end
        end
    end
    task setup(input integer p);
        begin
            cpu_rst=1;pulse;cpu_rst=0;
            // Host fixture preloads initial CPU bank state. All subsequent
            // switching is performed by real instructions and actual MMIO.
            store.bank=p;window.bank_index=14'h567;window.write_protect=1;
            for(integer k=0;k<16384;k=k+1)localram[k]=0;
            for(integer k=0;k<4096;k=k+1)begin external[k]=16'hdead;data_bank[k]=16'hbeef;end
            localram[LEASE]=16'h1234;localram[LEASE+1]=16'h5678;localram[LEASE+2]=16'h9abc;localram[LEASE+3]=16'hdef0;localram[LEASE+4]=1;
            for(integer k=0;k<5;k=k+1)localram[45+k]=h[k];
            localram[44]=2;localram[20]=2;localram[31]=2;
        end
    endtask
    task drive_scan(input integer entry,input integer exp_status,exp_state,input bit change_lease);
        integer nr;
        begin
            nr=0;start(entry,0);run(console_pc);
            while(localram[44]==7)begin
                ck(selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"selectors restored at yield");
                ck(localram[STATE]!=2&&localram[27]==1&&localram[28]==nr+1&&localram[29]==0&&localram[30]==0,"stage unpublished, exact sector");
                nr=nr+1;ck(nr<=sectors,"bounded directory sector");
                localram[27]=0;localram[31]=2;
                for(integer k=0;k<256;k=k+1)localram[3840+k]=media[(nr-1)*256+k];
                if(nr==1&&change_lease)localram[LEASE+3]^=1;
                start(dir_wait,0);run(console_pc);
            end
            scans+=nr;
            ck(selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"selectors restored at return");
            ck(localram[44]==exp_status&&localram[STATE]==exp_state,"ordinary parser status + private state");
            if(exp_state==2)begin
                ck(localram[COUNT]==count,"complete stage count");
                for(integer k=0;k<count*16;k=k+1)ck(external[k]==expected_bank[k],"exact independent CRC/metadata record");
            end else ck(localram[COUNT]==0,"revocation clears count");
        end
    endtask
    task Q(input integer op,owner,token,expected_status);
        integer rb,wb,tb,ib;
        begin
            rb=reads;wb=writes;tb=retired;ib=irq_returns;
            for(integer z=0;z<25;z=z+1)localram[QREQ+z]=0;
            localram[QREQ]=op;localram[QREQ+1]=owner;localram[QREQ+2]=token;
            if(op==1)begin localram[QREQ+4]=1;localram[QREQ+5]=42;end
            for(integer z=0;z<17;z=z+1)qwant[z]=0;qwant[0]=expected_status;
            if(op==1&&expected_status==1)qwant[1]=owner_profile?localram[QHW]+1:1;
            if(op==2&&expected_status==1)begin
                for(integer z=0;z<9;z=z+1)qwant[3+z]=query[z];
                for(integer z=0;z<5;z=z+1)qwant[12+z]=meta[z];
            end
            querying=1;irq_phase=(sel==3)?1:0;irq_goal=irq_count+1;start(qentry,16'ha123);run(qreturn);querying=0;
            ck(cpu.reg_d==16'ha123&&selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"query fixed return");
            ck(irq_returns==irq_count&&irq_count==irq_goal,"query IRQ returned");
            for(integer z=0;z<17;z=z+1)ck(localram[QOUT+z]===qwant[z],"exact query result");
            if(owner_profile)$display("OWNER_METRIC %0d %0d 2 %0d %0d %0d %0d %0d %0d %0d %0d",i,sel,op,localram[QOUT],steps,retired-tb,reads-rb,writes-wb,irq_returns-ib,localram[OACTIVE]);
        end
    endtask
    task F(input integer op,owner,token,index,status);
        integer rb,wb,tb,ib;
        begin
            rb=reads;wb=writes;tb=retired;ib=irq_returns;
            localram[FREQ]=op;localram[FREQ+1]=owner;localram[FREQ+2]=token;localram[FREQ+3]=index;
            if(op==1&&localram[FSTATE]==0)for(integer z=4;z<10;z=z+1)localram[FREQ+z]=16'hffff;
            file_calling=1;irq_phase=(sel==3)?1:0;irq_goal=irq_count+1;start(fentry,16'hface);run(freturn);file_calling=0;fcalls=fcalls+1;
            if(!fault)begin
                ck(cpu.reg_d==16'hface&&selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0&&localram[FBUSY]==0,"FILE restores D and selectors");
                ck(irq_count==irq_goal&&irq_returns==irq_count,"file IRQ returned");
                if(status>=0)ck(localram[FOUT]==status,"expected file status");
                if(localram[FSTATE]==1)for(integer z=0;z<5;z=z+1)ck(localram[FOUT+z]==0,"no pending file output");
                if(owner_profile)$display("OWNER_METRIC %0d %0d 3 %0d %0d %0d %0d %0d %0d %0d %0d",i,sel,op,localram[FOUT],steps,retired-tb,reads-rb,writes-wb,irq_returns-ib,localram[OACTIVE]);
            end
        end
    endtask
    task host_write(input [3:0] a,input [31:0] v);begin ha=a;hd=v;hwr=1;pulse;hwr=0;pulse;end endtask
    task host_read(input [3:0] a,input [31:0] v);begin ha=a;#1;ck(hr===v,"exact host response");end endtask
    task deliver_sector;
        reg [31:0] id;
        begin
            ck(sector_no<8,"bounded file sector");
            start(freturn,0); // park on a real stable common continuation while host fills sector
            host_read(0,32'h25);host_read(1,32'h87654321);host_read(3,{16'b0,meta[0]}+sector_no);
            ha=2;#1;id=hr;ck(id==sector_no+1,"fresh request token");
            if(mode==12)begin
                localram[21]=localram[35]+16'd1000; // native HAL timer elapsed; cancel queued
            end else begin
                host_write(5,id);host_write(6,1);host_read(0,32'h24);
                if(mode==9)host_write(6,32'h5503);
                else begin
                    for(integer z=0;z<(mode==10?255:256);z=z+1)begin
                        host_write(7,z);host_write(8,{16'b0,payload[sector_no*256+z]});
                    end
                    host_write(6,2);
                end
            end
            sector_no=sector_no+1;file_sectors=file_sectors+1;
        end
    endtask
    task drain;
        integer loops;
        begin
            loops=0;
            while((localram[27]!=0||localram[33]!=0||localram[31]==1)&&loops<1000)begin
                hal_calling=1;start(halentry,0);run(console_pc);hal_calling=0;ha=0;#1;
                if(hr[0])deliver_sector();
                loops=loops+1;
            end
            ck(loops<1000&&localram[27]==0&&localram[33]==0&&localram[31]!=1,"drained actual HAL");
            host_read(0,32'h20);
        end
    endtask
    task issue_owner(input integer wanted);
        integer rb,wb,tb,ib;
        begin
            rb=reads;wb=writes;tb=retired;ib=irq_returns;
            localram[2785]=1;localram[9664]=3;localram[3000]=1;
            start(oissue,16'hface);run(oissued);
            $display("OWNER_METRIC %0d %0d 0 0 %0d %0d %0d %0d %0d %0d %0d",i,sel,wanted!=0,steps,retired-tb,reads-rb,writes-wb,irq_returns-ib,localram[OACTIVE]);
            ck(localram[OACTIVE]==wanted&&localram[OARM]==0,"actual validated launch issues monotonic owner");
            localram[155]=14;localram[2805]=2;
        end
    endtask
    task revoke_owner;
        integer rb,wb,tb,ib;
        begin
            rb=reads;wb=writes;tb=retired;ib=irq_returns;
            start(orevoke,16'ha123);run(orevoked);
            $display("OWNER_METRIC %0d %0d 1 0 1 %0d %0d %0d %0d %0d %0d",i,sel,steps,retired-tb,reads-rb,writes-wb,irq_returns-ib,localram[OACTIVE]);
            ck(cpu.reg_d==16'ha123&&localram[OACTIVE]==0&&localram[OARM]==0&&localram[FSTATE]==0&&localram[TICKET]==0,"actual app teardown revokes, D preserved");
            ck(localram[3612]==0&&localram[3613]==0&&localram[3614]==0&&selected==sel,"exact fixed return and scratch clear");
            ck(localram[QMOUNT]==1&&localram[COUNT]==count,"protected snapshot remains current");
        end
    endtask
    initial begin
        if($value$plusargs("owner_profile=%d",owner_profile)&&owner_profile)begin
            if(!$value$plusargs("oissue=%d",oissue)||!$value$plusargs("oissued=%d",oissued)||!$value$plusargs("orevoke=%d",orevoke)||!$value$plusargs("orevoked=%d",orevoked)||!$value$plusargs("ostop=%d",ostop))$fatal(1,"owner args");
        end
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("dir=%d",dir_begin)||!$value$plusargs("wait=%d",dir_wait)||
           !$value$plusargs("console=%d",console_pc)||!$value$plusargs("fail=%d",fail_pc)||!$value$plusargs("trap=%d",trap_pc)||
           !$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("cold_done=%d",cold_done)||
           !$value$plusargs("qentry=%d",qentry)||!$value$plusargs("qreturn=%d",qreturn)||
           !$value$plusargs("fentry=%d",fentry)||!$value$plusargs("freturn=%d",freturn)||!$value$plusargs("halentry=%d",halentry)||!$value$plusargs("fsentry=%d",fsentry))$fatal(1,"args");
        $readmemh(romfile,expected);pulse;rst=0;load(4);
        f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"cases");
        for(i=0;i<n;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d %d %d",sel,mode,sectors,count,bytes_count,expected_file_status,expected_sectors)!=7)$fatal(1,"case");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",h[j])!=1)$fatal(1,"header");
            for(j=0;j<sectors*256;j=j+1)if($fscanf(f,"%h",media[j])!=1)$fatal(1,"disk");
            for(j=0;j<count*16;j=j+1)if($fscanf(f,"%h",expected_bank[j])!=1)$fatal(1,"bank oracle");
            for(j=0;j<9;j=j+1)if($fscanf(f,"%h",query[j])!=1)$fatal(1,"query");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",meta[j])!=1)$fatal(1,"metadata");
            if($fscanf(f,"%d",payload_words)!=1)$fatal(1,"payload count");
            for(j=0;j<payload_words;j=j+1)if($fscanf(f,"%h",payload[j])!=1)$fatal(1,"payload");
            setup(sel);storage_reset=1;start(freturn,0);pulse;storage_reset=0;host_write(4,32'h87654321);host_write(6,0);host_read(0,32'h20);
            localram[131]=16'hcafe;for(j=110;j<115;j=j+1)localram[j]=16'hface;
            for(j=4096;j<6144;j=j+1)localram[j]=16'habcd;
            irq_phase=(sel==3)?1:0;irq_goal=irq_count+1;drive_scan(dir_begin,8,2,0);
            ck(irq_goal==irq_count&&irq_returns==irq_count,"mount IRQ returned");
            sector_no=0;base_fw=filewrites;base_fr=filereads;base_hr=halreads;base_meta=qreads;
            if(owner_profile)begin
                Q(1,7,0,5);F(1,7,1,0,5);
                ck(localram[QHW]==0&&localram[FHW]==0&&qreads==base_meta,"absent owner denies before metadata");
                issue_owner(1);ck(localram[OHIGH]==1,"first actual generation");
                localram[155]=13;Q(1,65535,0,5);F(1,65535,1,0,5);localram[155]=14;
                localram[2805]=0;Q(1,65535,0,5);localram[2805]=2;
                localram[2785]=0;F(1,65535,1,0,5);localram[2785]=1;
                ck(localram[QHW]==0&&localram[FHW]==0&&qreads==base_meta,"live generation outside actual scheduler phase denied");
                Q(1,65535,0,1);ck(localram[QREQ+1]==1,"forged request stamped");
                Q(2,7,1,1);ck(localram[3574]==1&&localram[TICKET]==1,"actual owner bound ticket");
                F(1,0,1,0,-1);
                ck(localram[FREQ+1]==1&&localram[3547]==1,"file owner stamped");
                if(mode==16)begin
                    ck(localram[FSTATE]==1&&localram[27]==1,"pending before actual exit");
                    hal_calling=1;start(halentry,0);run(console_pc);hal_calling=0;ha=0;#1;
                    ck(localram[33]!=0&&hr[0],"actual transport request outstanding");
                    start(orevoke,0);run(ostop);
                    ck(localram[OACTIVE]==0&&localram[FSTATE]==1&&localram[33]!=0&&localram[FOUT]==0,"pending teardown fail-stop retains HAL");
                    host_read(0,32'h25);
                    $display("OWNER pending fail-stop sel=%0d",sel);
                end else begin
                    while(localram[FSTATE]==1)begin
                        Q(2,65535,1,11);F(3,7,1,0,0);drain();F(2,999,65535,65535,-1);
                    end
                    ck(localram[FOUT]==1&&localram[FOUT+2]==bytes_count&&sector_no==expected_sectors,"real owner-bound complete file");
                    ck(filewrites-base_fw==payload_words&&filereads-base_fr==payload_words,"exact stage readback");
                    for(j=0;j<payload_words;j=j+1)ck(data_bank[j]===payload[j],"exact payload");
                    F(3,7,2,0,5);
                    if(bytes_count>0)begin
                        j=(bytes_count-1)/2;F(3,65535,1,j,1);ck(localram[FOUT+3]==payload[j]&&localram[FOUT+4]==bytes_count-2*j,"stamped fetch exact byte");
                    end
                    Q(4,1,0,9);ck(localram[FSTATE]==2,"request cannot teardown owner");
                    revoke_owner();ck(localram[OHIGH]==1&&localram[FHW]==1&&localram[QHW]==1,"teardown retains high waters");
                    Q(1,65535,0,5);F(3,1,1,0,5);
                    issue_owner(2);Q(1,1,0,1);ck(localram[QOUT+1]==2,"fresh query token");
                    Q(2,1,1,5);F(3,1,1,0,5);revoke_owner();
                    localram[OHIGH]=65534;issue_owner(65535);revoke_owner();issue_owner(0);
                    Q(1,65535,0,5);F(1,65535,1,0,5);ck(localram[OHIGH]==65535&&localram[OACTIVE]==0,"no wrap");
                    ck(localram[44]==8&&localram[131]==16'hcafe,"legacy status unchanged");
                    for(j=110;j<115;j=j+1)ck(localram[j]==16'hface,"legacy metadata unchanged");
                    for(j=4096;j<6144;j=j+1)ck(localram[j]==16'habcd,"legacy buffer unchanged");
                    start(0,0);run(cold_done);
                    ck(localram[OHIGH]==0&&localram[OACTIVE]==0&&localram[LEASE+4]==0,"cold resets local generation and disarms lease");
                end
                $display("OWNER case %0d bytes=%0d mode=%0d sectors=%0d",i,bytes_count,mode,sector_no);
            end else begin
            payload_flip=mode==7;write_damage=mode==8;commit_flip=mode==13;bank_error=mode==15;allow_fault=mode==15;
            if(mode!=1)begin
                Q(1,7,0,1);Q(2,7,1,1);
                ck(localram[TICKET]==1&&localram[3574]==7&&localram[3575]==1&&localram[3576]==0,"matched owner/index ticket");
            end
            if(mode==2)localram[3574]=8;
            if(mode==3)Q(2,7,1,2);
            if(mode==4)external[13]^=1;
            if(mode==5)localram[49]^=1;
            F(1,7,1,0,-1);
            while(localram[FSTATE]==1&&!fault)begin
                ck(localram[TICKET]==0,"ticket consumed once");
                Q(2,7,1,11);F(3,7,1,0,0);
                if(mode==11)localram[43]=3;
                drain();
                if(mode==6)localram[LEASE+3]^=1;
                F(2,999,65535,65535,-1);
            end
            ck(sector_no==expected_sectors,"exact file sector count");
            if(mode==0||mode>=6)ck(qreads-base_meta==32,"actual match and exact protected record re-read");
            else if(mode==1)ck(qreads==base_meta,"no match no metadata read");
            else if(mode==4)ck(qreads-base_meta==32,"corrupt checked record re-read");
            else ck(qreads-base_meta==16,"wrong ticket or header does not re-read");
            if(mode==11)ck(localram[43]==3&&localram[FSTATE]==0,"deferred legacy command preserved after file revocation");
            if(mode==15)begin
                ck(fault&&localram[FOUT]==0,"backend fault unpublished");faults=faults+1;
                ck(localram[44]==8&&localram[131]==16'hcafe,"raw legacy status unchanged before cold");
                for(j=110;j<115;j=j+1)ck(localram[j]==16'hface,"raw legacy metadata unchanged before cold");
                for(j=4096;j<6144;j=j+1)ck(localram[j]==16'habcd,"legacy buffer unchanged before cold");
                cpu_rst=1;pulse;cpu_rst=0;
                // Reentry is not a successful retry; actual cold boot disarms.
                start(0,0);allow_fault=0;run(cold_done);
                ck(localram[FSTATE]==0&&localram[FHW]==0&&localram[FOUT]==0&&localram[TICKET]==0,"cold disarm after fault");
            end else begin
                ck(localram[FOUT]==expected_file_status,"exact final file status");
                ck(localram[TICKET]==0,"no reusable ticket");
                if(expected_file_status==1)begin
                    ck(localram[FOUT+1]==1&&localram[FOUT+2]==bytes_count&&localram[FSTATE]==2,"complete file handle/length");
                    ck(filewrites-base_fw==payload_words&&filereads-base_fr==payload_words,"exact stage readback");
                    for(j=0;j<payload_words;j=j+1)ck(data_bank[j]===payload[j],"exact payload");
                    for(j=payload_words;j<4096;j=j+1)ck(data_bank[j]===16'hbeef,"stage bounded");
                    F(3,8,1,0,5);F(3,7,2,0,5);
                    if(bytes_count>0)begin
                        j=(bytes_count-1)/2;F(3,7,1,j,1);
                        ck(localram[FOUT+3]==payload[j]&&localram[FOUT+4]==bytes_count-2*j,"last word valid bytes");
                        F(3,7,1,0,1);ck(localram[FOUT+3]==payload[0],"first word exact");
                    end
                    F(3,7,1,(bytes_count+1)/2,9);F(3,7,1,65535,9);
                    Q(4,8,0,1);ck(localram[FSTATE]==2,"other owner teardown leaves file");
                    Q(4,7,0,1);ck(localram[FSTATE]==0,"same owner teardown revokes file");
                    F(3,7,1,0,5);F(1,7,1,0,5);
                end else for(j=1;j<5;j=j+1)ck(localram[FOUT+j]==0,"no stale private results");
            end
            if(mode!=15)begin
                ck(localram[44]==8&&localram[131]==16'hcafe,"raw legacy status unchanged");
                for(j=110;j<115;j=j+1)ck(localram[j]==16'hface,"raw legacy metadata unchanged");
                for(j=4096;j<6144;j=j+1)ck(localram[j]==16'habcd,"legacy buffer unchanged");
            end
            $display("case %0d bytes=%0d mode=%0d file sectors=%0d",i,bytes_count,mode,sector_no);$fflush;
            end
        end
        ck(irq_count==irq_returns,"all IRQs returned");
        $display("PASS DOS1d3b linked actual CPU/overlay/sector transport: %0d cases, %0d file calls, %0d file sectors, %0d indexed reads, %0d retires, %0d checks, %0d data writes, %0d WP reads, %0d IRQs, %0d bus fail-stop",n,fcalls,file_sectors,halreads,retired,checks,filewrites,filereads,irq_count,faults);$finish;
    end
endmodule

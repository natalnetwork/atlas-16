// DOS1d1: actual CPU, four-page instruction store, data bank bridge/window.
// Trusted test harness places parser entry PC and supplies sector HAL data.
// No live storage, public SYS service or physical FPGA qualification.
`timescale 1ns/1ps
module tb_atlas_dos_snapshot_integration #(parameter READER=0, STAGING_ONLY=0, CHECK_PREFLIGHT=0, WIDE_CHECK=0, LOOKUP_RECHECK=0);
    localparam MAX_PAGES=WIDE_CHECK?8:4, STORE_WORDS=24576+8192*MAX_PAGES;
    localparam AW=$clog2(STORE_WORDS+1), PW=$clog2(MAX_PAGES+1), BW=$clog2(MAX_PAGES);
    logic clk=0,rst=1,cpu_rst=1,host_hold=1;
    logic [4:0] cmd=0;
    logic [PW-1:0] pages_to_load=MAX_PAGES;
    logic [AW-1:0] load_addr=0;
    logic [15:0] load_data=0;
    wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
    wire [AW-1:0] written,verified;
    wire [15:0] selector,inst,addr,alu,bank_data;
    wire [PW-1:0] published;
    wire [BW-1:0] selected;
    wire [14:0] pc;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
    wire [15:0] qa,qd,sd,md;
    wire [25:0] ma;
    reg [15:0] expected[0:STORE_WORDS-1],localram[0:16383],external[0:4095],expected_bank[0:4095];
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
    reg querying=0,inject_error=0,flip_commit=0,checking=0,rechecking=0;
    integer lookup_boundary,recheck_cases=0,recheck_reads=0,recheck_start_reads=0;
    integer check_boundary,key_poll,check_cases=0,check_reads=0,wide_switch_requests=0,wide_irqs=0,wide_bank_retires=0;
    reg [15:0] qwant[0:16],qlegacy[0:9215];
    integer qentry,qreturn,qcommits=0,qcalls=0,qreads=0,qfaults=0,qcase_count=0;
    wire [15:0] local_data=addr<16384?localram[addr]:(addr==16'h64a0 ? selector:16'd0);
    wire irq_forward,irq_accept,irq_return_commit,irq_context;
    wire irq_req=!cpu_rst&&!blocked&&irq_count<irq_goal&&!irq_context&&
        localram[BUSY]==1&&((irq_phase==0&&pc<15'h6000&&selected!=3)||(irq_phase==1&&pc>=15'h6000&&selected==((WIDE_CHECK&&checking)?4:3)));
    wire irq_return=legacy_we&&addr==16'd25717&&alu==1;
    atlas_instruction_overlay #(.MAX_PAGES(MAX_PAGES)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),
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
    task command(input [4:0] command_code,input [AW-1:0] a,input [15:0] d);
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
            ck(steps<5000000&&!fault,"bounded parser / gate");
            if(missing_page)ck(pc==fail_pc&&sel_fault,"missing fourth page traps");
            else ck(pc==target&&!sel_fault&&!irq_fault&&!load_fault,"expected parser yield");
        end
    endtask
    always @(posedge clk)begin
        clocks<=clocks+1;
        if(rst)begin pending<=0;rv_q<=0;read_error<=0;saved_error<=0;end
        else begin
            if(mv&&mr)begin
                if(querying)begin
                    ck(ma[25:12]==218&&localram[STATE]==2&&!mw&&window.write_protect,"exclusive protected query bank");
                    ck(localram[QINDEX]<localram[COUNT]&&ma[11:4]==localram[QINDEX],"exact query index");
                    qreads<=qreads+1;
                end else if(checking)begin
                    ck(CHECK_PREFLIGHT&&ma[25:12]==218&&localram[STATE]==(rechecking?0:3)&&!mw&&window.write_protect,"preflight exclusively protected read");
                    ck(ma[11:0]<16*localram[COUNT],"preflight bounded read");
                    check_reads<=check_reads+1;
                    if(rechecking)begin ck(ma[11:0]==check_reads-recheck_start_reads,"recheck exact sequential effective read");recheck_reads<=recheck_reads+1;end
                end else begin
                    ck(ma[25:12]==218&&localram[STATE]==1,"exclusive staged bank");
                    ck((mw&&!window.write_protect)||(!mw&&window.write_protect),"protected readback");
                    ck(localram[245]>0&&ma[11:4]==localram[245]-1,"exact record index");
                end
                saved_error<=querying&&inject_error&&!mw&&ma[11:0]==5;
                if(!mw&&ma[11:0]==flip_read)begin flip_read=-1;localram[LEASE+3]<=localram[LEASE+3]^16'd1;end
                pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;delay_count<=2+clocks%3;
                if(mw)writes<=writes+1;else reads<=reads+1;
            end
            if(pending)begin
                if(delay_count>0)delay_count<=delay_count-1;
                else begin pending<=0;rv_q<=1;rd_q<=external[saved_addr[11:0]];read_error<=saved_error;
                    if(saved_write)external[saved_addr[11:0]]<=saved_data^(saved_addr[11:0]==bad_write?16'd1:16'd0);end
            end
            if(rv&&rr)begin rv_q<=0;read_error<=0;end
        end
        if(!rst&&!cpu_rst&&!blocked)begin
            if(retire)begin
                retired<=retired+1;
                ck(inst===expected[pc+(pc>=15'h6000 ? 8192*selected:0)],"exact linked instruction");
                if(pc>=15'h6000)begin
                    ck((selected==3||(WIDE_CHECK&&checking&&selected==4&&localram[3525]==(rechecking?10:9)))&&localram[BUSY]==1,"far page bound to gate");
                    if(WIDE_CHECK&&selected==4)wide_bank_retires<=wide_bank_retires+1;
                end
                if(WIDE_CHECK&&legacy_we&&addr==16'h64a0&&(alu==4||selected==4))begin
                    ck(checking&&localram[3525]==(rechecking?10:9)&&((alu==4&&selected==3)||(alu==3&&selected==4)),"actual checked cold cross-bank selector request");
                    wide_switch_requests<=wide_switch_requests+1;
                end
                if(legacy_we&&addr==16'h64a0)ck(pc<15'h6000&&!irq_context,"selector only common foreground");
                if(querying&&ri&&!owned&&addr<16384)
                    ck((addr>=3200&&addr<=3526)||(addr>=6912&&addr<9216)||addr==20||(addr>=45&&addr<=49)||addr==245||addr==9998||(irq_context&&(addr==21||addr==22)),"reader bounded local read");
            end
            if(hold)ck(!retire&&!legacy_we,"no retirement during bank hold");
            if(irq_accept)begin irq_count<=irq_count+1;irq_phase<=1-irq_phase;if(WIDE_CHECK&&selected==4)wide_irqs<=wide_irqs+1;end
            if(irq_return_commit)irq_returns<=irq_returns+1;
            if(legacy_we&&!owned)begin
                if(addr<16384)begin
                    if(STAGING_ONLY&&addr==STATE&&alu==2)$fatal(1,"staging profile must never publish native ready");
                    if(STAGING_ONLY&&addr==QMOUNT&&alu!=0)$fatal(1,"staging profile must never publish native mount");
                    if(addr==STATE&&alu==(STAGING_ONLY?3:2))ck(localram[COUNT]==localram[245]&&localram[245]==localram[47],"status last after all entries");
                    if(querying)begin
                        ck((addr>=3200&&addr<=3526)||addr==9998||(irq_context&&(addr==21||addr==22)),"reader bounded local write");
                        ck(!(addr>=QREQ&&addr<QREQ+25)&&!(addr>=LEASE&&addr<LEASE+5),"reader does not write request/lease");
                        if(addr==QOUT&&alu!=0)begin
                            ck(alu==qwant[0],"query status exact");
                            for(integer z=1;z<17;z=z+1)ck(localram[QOUT+z]==qwant[z],"query status-last exact result");
                            qcommits<=qcommits+1;
                        end
                        if(flip_commit&&addr==QOUT+16&&localram[QOUT+3]!=0)begin
                            flip_commit=0;localram[LEASE+3]<=localram[LEASE+3]^16'd1;
                        end
                    end
                    if(addr>=LEASE&&addr<LEASE+5&&pc>=15'h6000)begin
                        if(CHECK_PREFLIGHT&&checking&&addr==LEASE+4&&alu==4)
                            ck(localram[LEASE+4]==(rechecking?5:3)&&localram[STATE]==(rechecking?0:3),"native consumes one-use request only");
                        else $fatal(1,"capture overwrote trusted lease");
                    end
                    if(CHECK_PREFLIGHT&&addr==STATE&&alu==4)
                        ck(checking&&localram[LEASE+4]==4&&localram[COUNT]==localram[245]&&localram[245]==localram[47]&&localram[QMOUNT]==0&&localram[QCOUNT]==0,"checked state last, no grant");
                    localram[addr]<=alu;
                end else ck(addr==16'h64a0||addr==16'd25635||addr==16'd25715||addr==16'd25717,"unexpected MMIO write");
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
            for(integer k=0;k<4096;k=k+1)external[k]=16'hdead;
            localram[LEASE]=16'h1234;localram[LEASE+1]=16'h5678;localram[LEASE+2]=16'h9abc;localram[LEASE+3]=16'hdef0;localram[LEASE+4]=STAGING_ONLY?2:1;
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
            if(exp_state==(STAGING_ONLY?3:2))begin
                ck(localram[COUNT]==count,"complete stage count");
                if(STAGING_ONLY)ck(localram[QMOUNT]==0&&localram[QCOUNT]==0&&localram[LEASE+4]==2,"pending stage is not native authority");
                for(integer k=0;k<count*16;k=k+1)ck(external[k]==expected_bank[k],"exact independent CRC/metadata record");
            end else ck(localram[COUNT]==0,"revocation clears count");
        end
    endtask
    task preflight(input integer kind);
        integer old_reads,old_writes,old_irq,expected_reads,old_wide_switch,old_wide_irq;
        begin
            // Parser has genuinely staged the records. The testbench
            // supplies the trusted provider request and completed shell
            // state; full shell provenance is tested separately in JS.
            localram[155]=1;localram[188]=6;localram[44]=8;localram[189]=1;
            localram[43]=0;localram[27]=0;localram[33]=0;localram[31]=2;localram[92]=0;
            localram[LEASE+4]=(kind==1)?2:3;
            if(kind==2)localram[LEASE+3]^=1;
            if(kind==3)localram[COUNT]^=1;
            if(kind==4)external[14]^=1;
            if(kind==5)localram[49]^=1;
            old_reads=reads;old_writes=writes;old_irq=irq_count;old_wide_switch=wide_switch_requests;old_wide_irq=wide_irqs;
            if(kind==0)begin irq_phase=1;irq_goal=irq_count+1;end
            checking=1;start(check_boundary,0);run(key_poll);checking=0;check_cases++;
            expected_reads=(kind==0)?16*count:((kind==4)?16:0);
            ck(reads-old_reads==expected_reads&&writes==old_writes,"exact preflight read count and no writes");
            ck(selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"preflight restores both selectors");
            ck(localram[QMOUNT]==0&&localram[QCOUNT]==0,"preflight never grants");
            if(WIDE_CHECK)begin
                ck(wide_switch_requests-old_wide_switch==(kind==1?0:2),"exact cold bank4 entry and page3 unwind");
                ck(wide_irqs-old_wide_irq==(kind==0?1:0),"actual interrupt in cold page4 only on positive case");
            end
            if(kind==0)begin
                ck(localram[STATE]==4&&localram[LEASE+4]==4&&irq_count==old_irq+1&&irq_returns==irq_count,"checked but not ready, IRQ restored");
                // Consumed marker cannot repeat the native operation.
                old_reads=reads;start(check_boundary,0);run(key_poll);
                ck(localram[STATE]==4&&reads==old_reads&&writes==old_writes,"consumed check cannot replay");
            end else if(kind==1)ck(localram[STATE]==3&&localram[LEASE+4]==2,"ordinary stage cannot check");
            else ck(localram[STATE]==0&&localram[COUNT]==0,"bad preflight revokes staging");
            if(kind==2)localram[LEASE+3]^=1;
            if(kind==4)external[14]^=1;
            if(kind==5)localram[49]^=1;
            localram[LEASE+4]=2; // provider revocation/reset for next fixture
        end
    endtask
    task post_lookup_check(input integer kind);
        integer old_reads,old_writes,old_irq,old_switch;
        begin
            // Real parser result and revoked state/count from drive_scan.
            // Trusted fixture restores only live lease marker and shell
            // context (JS suite independently exercises exact host hooks).
            ck(localram[STATE]==0&&localram[COUNT]==0&&localram[44]==9,"lookup really revoked proof before recheck");
            for(integer k=0;k<4;k=k+1)ck(localram[LEASE+5+k]==localram[LEASE+k],"saved generation retained");
            for(integer k=0;k<count*16;k=k+1)ck(external[k]==expected_bank[k],"retained record exact after actual lookup");
            localram[155]=5;localram[189]=1;localram[43]=0;localram[27]=0;localram[33]=0;localram[31]=2;
            localram[LEASE+4]=(kind==1)?0:5;
            if(kind==2)localram[LEASE+3]^=1;
            if(kind==3)localram[COUNT]=1;
            if(kind==4)external[14]^=1;
            if(kind==5)localram[49]^=1;
            if(kind==6)localram[44]=10;
            if(kind==7)localram[92]=0;
            if(kind==8)localram[27]=1;
            if(kind==9)localram[245]^=1;
            old_reads=reads;old_writes=writes;old_irq=irq_count;old_switch=wide_switch_requests;
            if(kind==0)begin irq_phase=1;irq_goal=irq_count+1;end
            recheck_start_reads=check_reads;checking=1;rechecking=1;start(lookup_boundary,0);run(console_pc);rechecking=0;checking=0;recheck_cases++;
            ck(reads-old_reads==(kind==0?16*count:kind==4?16:0)&&writes==old_writes,"bounded recheck and no record write");
            ck(wide_switch_requests-old_switch==(kind==1?0:2),"actual recheck cold entry and unwind");
            ck(selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0,"both selectors restored");
            ck(localram[QMOUNT]==0&&localram[QCOUNT]==0,"no ready grant");
            if(kind==0)begin
                ck(localram[STATE]==4&&localram[LEASE+4]==4&&localram[COUNT]==count&&irq_count==old_irq+1&&irq_returns==irq_count,"actual recheck status last and IRQ");
                old_reads=reads;start(lookup_boundary,0);run(console_pc);ck(reads==old_reads&&localram[STATE]==4,"consumed marker never replays");
                localram[3610]=1;localram[3611]=1;localram[155]=14;localram[2785]=1;localram[2805]=2;
                localram[QREQ]=1;localram[QREQ+4]=1;localram[QREQ+5]=42;
                start(qentry,0);run(qreturn);ck(localram[QOUT]==10&&localram[STATE]==0&&reads==old_reads,"actual owner query still denied");
            end else ck(localram[STATE]==0&&localram[COUNT]==0,"failed recheck not checked");
        end
    endtask
    `include "tb_atlas_dos_snapshot_reader_body.svh"
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("dir=%d",dir_begin)||!$value$plusargs("wait=%d",dir_wait)||
           !$value$plusargs("lookup=%d",lookup_begin)||!$value$plusargs("header=%d",header_begin)||
           !$value$plusargs("console=%d",console_pc)||!$value$plusargs("fail=%d",fail_pc)||
           !$value$plusargs("fatal=%d",fatal_pc)||!$value$plusargs("trap=%d",trap_pc)||
           !$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("cold_done=%d",cold_done))$fatal(1,"fixture args");
        if(STAGING_ONLY&&(!$value$plusargs("qentry=%d",qentry)||!$value$plusargs("qreturn=%d",qreturn)||READER))$fatal(1,"stage-only query test arguments");
        if(CHECK_PREFLIGHT&&(!STAGING_ONLY||!$value$plusargs("check_boundary=%d",check_boundary)||!$value$plusargs("key_poll=%d",key_poll)))$fatal(1,"preflight fixture args");
        if(WIDE_CHECK&&(!CHECK_PREFLIGHT||!STAGING_ONLY||READER))$fatal(1,"wide check fixture profile");
        if(LOOKUP_RECHECK&&(!WIDE_CHECK||!$value$plusargs("lookup_boundary=%d",lookup_boundary)))$fatal(1,"lookup recheck fixture args");
        $readmemh(romfile,expected);pulse;rst=0;load(MAX_PAGES);
        f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"cases");
        for(i=0;i<n;i=i+1)begin
            if($fscanf(f,"%d %d %d %d",sel,mode,sectors,count)!=4)$fatal(1,"case");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",h[j])!=1)$fatal(1,"header");
            for(j=0;j<sectors*256;j=j+1)if($fscanf(f,"%h",media[j])!=1)$fatal(1,"disk");
            for(j=0;j<count*16;j=j+1)if($fscanf(f,"%h",expected_bank[j])!=1)$fatal(1,"bank oracle");
            for(j=0;j<9;j=j+1)if($fscanf(f,"%h",query[j])!=1)$fatal(1,"query");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",meta[j])!=1)$fatal(1,"metadata");
            setup(sel);prewrites=writes;prereads=reads;bad_write=-1;flip_read=-1;
            irq_phase=(sel==3)?1:0;irq_goal=irq_count+1;irq_start=irq_count;
            expect_status=8;expect_stage=(mode==0)?(STAGING_ONLY?3:2):0;
            if(mode==1)localram[49]^=1;
            if(mode==1)expect_status=4;
            if(mode==2)localram[LEASE+4]=0;
            if(STAGING_ONLY&&mode==7)localram[LEASE+4]=1;
            if(mode==4)bad_write=8;
            if(mode==5)flip_read=5;
            drive_scan(dir_begin,expect_status,expect_stage,mode==3);
            ck(irq_count==irq_start+1&&irq_returns==irq_count&&localram[21]==1,"actual common IRQ completed");
            if(mode==0)begin
                ck(writes-prewrites==16*count&&reads-prereads==16*count,"all records written/read exactly once");
                if(CHECK_PREFLIGHT)begin
                    preflight(0);
                    // Ready check must deny state 4/marker4 too; no bank
                    // read even with the actual checked live-owner query.
                    localram[LEASE+4]=4;
                end
                if(STAGING_ONLY)begin
                    // Explicit fixture-only live owner; a pending stage
                    // still refuses the actual private native query gate.
                    localram[3610]=1;localram[3611]=1;localram[155]=14;localram[2785]=1;localram[2805]=2;
                    localram[QREQ]=1;localram[QREQ+4]=1;localram[QREQ+5]=42;
                    prewrites=writes;prereads=reads;
                    start(qentry,0);run(qreturn);
                    ck(localram[QOUT]==10&&localram[STATE]==0&&localram[QMOUNT]==0&&localram[QCOUNT]==0,"pending native stage refuses live-owner query");
                    ck(writes==prewrites&&reads==prereads,"private query cannot read or write stage bank");
                    localram[3610]=0;localram[155]=0;localram[2785]=0;localram[2805]=0;if(CHECK_PREFLIGHT)localram[LEASE+4]=2;
                end
                if(count!=0)begin
                    for(j=0;j<9;j=j+1)localram[93+j]=query[j];
                    prewrites=writes;drive_scan(lookup_begin,9,0,0);
                    for(j=0;j<5;j=j+1)ck(localram[110+j]==meta[j],"legacy file lookup exact metadata");
                    ck(writes==prewrites,"lookup never stages candidate");
                end
                for(j=0;j<5;j=j+1)localram[45+j]=h[j];
                localram[44]=2;drive_scan(dir_begin,8,STAGING_ONLY?3:2,0);
                if(CHECK_PREFLIGHT&&count>0&&sel==1)begin
                    preflight(1);
                    for(integer k=2;k<=5;k=k+1)begin
                        if(k!=2)begin localram[44]=2;drive_scan(dir_begin,8,3,0);end
                        preflight(k);
                    end
                end
                localram[43]=1;start(header_begin,1);run(console_pc);
                ck(localram[STATE]==0&&localram[COUNT]==0&&localram[44]==1,"header invalidates before read");
            end
            if(mode==2||mode==3||(STAGING_ONLY&&mode==7))ck(writes==prewrites,"no bank writes with absent/stale lease");
            if(mode==4||mode==5)ck(writes-prewrites==16,"readback/revocation suppresses subsequent stage");
        end
        if(LOOKUP_RECHECK)begin
            // Last fixture is a valid three-record image with an invalid
            // stage marker scenario. Start fresh for each recheck fault.
            sel=1;mode=9;i=n;
            for(integer k=0;k<=9;k=k+1)begin
                setup(sel);irq_goal=irq_count;bad_write=-1;flip_read=-1;
                drive_scan(dir_begin,8,3,0);preflight(0);
                localram[LEASE+4]=0;localram[155]=5;localram[189]=1;
                for(j=0;j<9;j=j+1)localram[93+j]=query[j];
                drive_scan(lookup_begin,9,0,0);
                for(j=0;j<5;j=j+1)ck(localram[110+j]==meta[j],"actual lookup result before recheck");
                post_lookup_check(k);
            end
        end
        if(READER)reader_test();
        // Cold bootstrap disarms, even if all private words were stale.
        setup(0);localram[STATE]=2;localram[COUNT]=3;localram[BUSY]=1;localram[3277]=1;
        if(READER)begin localram[QHW]=16'hffff;localram[QMOUNT]=1;localram[QSLOTS]=1;localram[QOUT]=1;end
        start(0,0);run(cold_done);
        ck(localram[STATE]==0&&localram[COUNT]==0&&localram[BUSY]==0&&localram[LEASE+4]==0&&localram[3277]==0,"cold boot disarms and clears gates");
        if(READER)ck(localram[QHW]==0&&localram[QMOUNT]==0&&localram[QSLOTS]==0&&localram[QOUT]==0,"cold boot resets private handles and result");
        // The narrow store still stages metadata, but the relocated cold
        // fifth bank must fail closed if not published. No read/commit.
        if(WIDE_CHECK)begin
            load(4);i=n;mode=8;sel=0;setup(sel);irq_goal=irq_count;
            drive_scan(dir_begin,8,3,0);
            localram[155]=1;localram[188]=6;localram[44]=8;localram[189]=1;
            localram[43]=0;localram[27]=0;localram[33]=0;localram[31]=2;localram[92]=0;localram[LEASE+4]=3;
            prereads=reads;prewrites=writes;checking=1;missing_page=1;
            start(check_boundary,0);run(key_poll);checking=0;missing_page=0;
            ck(reads==prereads&&writes==prewrites&&localram[STATE]!=4&&localram[STATE]!=2,"missing fifth page cannot check or grant");
        end
        // Missing fourth page: actual checked far gate, not a software mock.
        load(3);i=n;mode=6;setup(0);missing_page=1;prewrites=writes;irq_goal=irq_count;
        start(dir_begin,0);run(console_pc);ck(writes==prewrites,"missing page no stage writes");
        if(READER)ck(irq_returns==irq_count,"all injected IRQ contexts returned before completion");
        if(LOOKUP_RECHECK)$display("PASS DOS1f4b1 native recheck: %0d cases, %0d recheck reads, %0d retires, %0d checks, %0d total writes, %0d total reads, %0d IRQs, %0d bank4 IRQs, %0d bank4 retires, %0d cold selector requests",recheck_cases,recheck_reads,retired,checks,writes,reads,irq_count,wide_irqs,wide_bank_retires,wide_switch_requests);
        else if(WIDE_CHECK)$display("PASS ROMBANK9h real CPU/overlay/adapter: %0d parser cases, %0d checked gates, %0d protected check reads, %0d retires, %0d checks, %0d writes, %0d total reads, %0d actual IRQs, %0d page4 IRQs, %0d page4 retires, %0d cold selector requests, missing pages fail-stop",n,check_cases,check_reads,retired,checks,writes,reads,irq_count,wide_irqs,wide_bank_retires,wide_switch_requests);
        else if(CHECK_PREFLIGHT)$display("PASS DOS1f4a real CPU/overlay/adapter: %0d parser cases, %0d checked gates, %0d protected check reads, %0d retires, %0d checks, %0d writes, %0d total reads, %0d actual IRQs, missing-page fail-stop",n,check_cases,check_reads,retired,checks,writes,reads,irq_count);
        else if(READER)$display("PASS DOS1d2 real CPU/overlay/adapter: %0d parser + %0d query cases, %0d queries, %0d sectors, %0d retires, %0d checks, %0d staged writes, %0d total bank reads (%0d query), %0d actual IRQs, %0d bus fail-stop, missing-page fail-stop",n,qcase_count,qcalls,scans,retired,checks,writes,reads,qreads,irq_count,qfaults);
        else if(STAGING_ONLY)$display("PASS DOS1f3 stage-only real CPU/overlay/adapter: %0d cases, %0d sectors, %0d retires, %0d checks, %0d writes, %0d readbacks, %0d actual IRQs, missing-page fail-stop",n,scans,retired,checks,writes,reads,irq_count);
        else $display("PASS DOS1d1 real CPU/overlay/adapter: %0d cases, %0d sectors, %0d retires, %0d checks, %0d writes, %0d readbacks, %0d actual IRQs, missing-page fail-stop",n,scans,retired,checks,writes,reads,irq_count);
        $finish;
    end
endmodule

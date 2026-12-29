// Actual synchronous Hack CPU + bank bridge + bank window.
// Only a delayed abstract external bank and readonly sector HAL are fixtures.
// No board, DDR/SD access or production ROM claim.
`timescale 1ns/1ps
module tb_atlas_dos_snapshot #(parameter RELOCATED=1);
    logic clk=0,rst=1,cpu_rst=1,mounting=0;
    wire [14:0] pc;
    wire [15:0] inst,addr,alu,bank_data;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se;
    wire [15:0] qa,qd,sd;
    wire mv,mr,mw,rv,rr,re;
    wire [25:0] ma;
    wire [15:0] md;
    reg [15:0] localram[0:16383],external[0:4095],saved_bank[0:4095],cache[0:2303],want[0:16],expected_bank[0:4095];
    reg [15:0] header[0:4],original[0:4095],altered[0:4095],request[0:24];
    wire [15:0] local_data=addr<16384?localram[addr]:16'hxxxx;
    reg pending=0,saved_write,saved_error,rv_q=0,re_q=0;
    reg [15:0] rd_q=0,saved_data;
    reg [25:0] saved_addr;
    integer delay_count=0,clock_count=0,reads=0,writes=0,retired=0;
    integer f,n,i,j,k,s,rc,calls,total_calls,total_sectors,total_cycles,cycles,scans,dir_sectors,
        entry,reads_expected,media_mode,patch_addr,patch_value,patch_mode,bad_write,inject,flip_read,lease_mode,pending_lease_mode,
        yield_pc,return_pc,count,records,prewrites,max_match,call_retires,max_match_cycles;
    reg [15:0] lease_words[0:4],pending_words[0:4],wordval;
    reg [1023:0] romfile,fixture;
    hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),.hold(hold),
        .instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),
        .mem_write(legacy_we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
        .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
        .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
        .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
        .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
    assign mr=!pending&&!rv_q&&clock_count%3!=0;
    assign rv=rv_q;assign re=re_q;
    // Test harness logical addresses map to the separately checked
    // candidate kernel range. Actual CPU addresses are never translated.
    function automatic integer ra(input integer a);
        begin
            ra=a;
            if(RELOCATED)begin
                if(a==249)ra=3200;else if(a==250)ra=3201;else if(a==260)ra=3202;
                else if(a>=263&&a<=267)ra=3203+a-263;
                else if(a>=280&&a<=299)ra=3210+a-280;
                else if(a>=400&&a<=416)ra=3230+a-400;
                else if(a>=420&&a<=469)ra=3250+a-420;
                else if(a>=1000&&a<1090)ra=a+2300;
                else if(a>=1200&&a<=1328)ra=a+2190;
            end
        end
    endfunction
    function automatic bit private_ram(input [15:0] a,input bit writing);
        if(RELOCATED)private_ram=(a>=3200&&a<=3517)&&(!writing||a<ra(420)||a>ra(424))&&(!writing||a!=ra(249));
        else private_ram=(a>=249&&a<=416)||(a>=420&&a<=468)||(a>=1000&&a<1090)||(a>=1200&&a<1328);
    endfunction
    task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
    task start(input integer which);begin
        localram[ra(249)]=which;cpu_rst=1;pulse;cpu_rst=0;
    end endtask
    task run;
        begin
            cycles=0;
            while(pc!==return_pc&&pc!==yield_pc&&!fault&&cycles<3000000)begin pulse;cycles=cycles+1;end
            if(pc!==return_pc&&pc!==yield_pc&&!fault)$fatal(1,"timeout case=%0d call=%0d pc=%h",i,k,pc);
            total_cycles=total_cycles+cycles;
        end
    endtask
    always @(posedge clk)begin
        clock_count<=clock_count+1;
        if(rst)begin pending<=0;rv_q<=0;rd_q<=0;re_q<=0;end
        else begin
            if(mv&&mr)begin
                if(ma[25:12]!=218)$fatal(1,"foreign external bank %h",ma);
                if(mw&&(!mounting||window.write_protect))$fatal(1,"write outside trusted build");
                if(!mw&&!window.write_protect)$fatal(1,"read without write-protect");
                if(mounting)begin
                    if(localram[ra(245)]<1||localram[ra(245)]>256||ma[11:4]!==localram[ra(245)]-1)$fatal(1,"capture wrong record %h count %d",ma,localram[ra(245)]);
                end else if(ma[11:4]!==localram[ra(1029)]||localram[ra(1029)]>255)$fatal(1,"lookup wrong record %h index %d",ma,localram[ra(1029)]);
                if(!mw&&ma[11:0]==flip_read)begin
                    flip_read=-1;localram[ra(423)]<=localram[ra(423)]^16'd1;
                end
                pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;
                saved_error<=(inject==1&&mw&&ma[11:0]==3)||(inject==2&&!mw&&ma[11:0]==5);
                delay_count<=2+clock_count%3;
                if(mw)writes<=writes+1;else reads<=reads+1;
            end
            if(pending)begin
                if(delay_count>0)delay_count<=delay_count-1;
                else begin
                    pending<=0;rv_q<=1;re_q<=saved_error;rd_q<=external[saved_addr[11:0]];
                    if(saved_write&&!saved_error)external[saved_addr[11:0]]<=saved_data^(saved_addr[11:0]==bad_write?16'd1:16'd0);
                end
            end
            if(rv&&rr)rv_q<=0;
        end
        if(!rst&&!cpu_rst)begin
            if(retire)retired<=retired+1;
            if(hold&&(retire||legacy_we))$fatal(1,"CPU retired while held");
            // Even successful adapter WP-suppressed writes would violate
            // this native trusted owner invariant.
            if(qv&&qr&&qw&&qa[15:12]==7&&(!mounting||window.write_protect))$fatal(1,"attempted forbidden window write");
            if(qv&&qr&&qw&&qa==16'h6430&&qd!==16'h4567&&qd!==16'd218&&qd!==(16'h4000|16'd218))$fatal(1,"foreign selector write %h",qd);
            if(retire&&ri&&!owned&&!((addr>=20&&addr<=245)||private_ram(addr,0)||(addr>=3840&&addr<4096)||(addr>=6912&&addr<9216)))
                $fatal(1,"unexpected local read %h pc %h",addr,pc);
            if(legacy_we&&!owned)begin
                if(!((addr>=20&&addr<=245)||private_ram(addr,1)||(addr>=6912&&addr<9216)))
                    $fatal(1,"unexpected local write %h pc %h",addr,pc);
                if(!mounting&&addr>=6912&&addr<9216)$fatal(1,"name snapshot changed outside mount");
                if(addr==ra(400)&&alu!=0)begin
                    if(alu!==want[0])$fatal(1,"wrong published status expected %d actual %d",want[0],alu);
                    for(integer z=1;z<17;z=z+1)if(localram[ra(400+z)]!==want[z])$fatal(1,"status published before full payload %d",z);
                end
                localram[addr]<=alu;
            end
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("yield=%d",yield_pc)||!$value$plusargs("return=%d",return_pc))$fatal(1,"args");
        $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
        total_cycles=0;total_calls=0;total_sectors=0;max_match=0;max_match_cycles=0;
        for(i=0;i<n;i=i+1)begin
            rst=1;cpu_rst=1;pulse;rst=0;inject=0;bad_write=-1;mounting=0;
            for(j=0;j<16384;j=j+1)localram[j]=0;
            for(j=0;j<4096;j=j+1)external[j]=16'hdead;
            if($fscanf(f,"%d %d",dir_sectors,calls)!=2||dir_sectors<1||dir_sectors>16||calls<1)$fatal(1,"header");
            for(j=0;j<5;j=j+1)if($fscanf(f,"%h",header[j])!=1)$fatal(1,"FS header");
            for(j=0;j<dir_sectors*256;j=j+1)if($fscanf(f,"%h",original[j])!=1)$fatal(1,"directory");
            localram[ra(420)]=16'h1234;localram[ra(421)]=16'h5678;localram[ra(422)]=16'h9abc;localram[ra(423)]=16'hdef0;localram[ra(424)]=1;
            localram[ra(449)]=16'h4567;for(j=0;j<17;j=j+1)want[j]=0;want[0]=1;
            start(6);run;if(pc!==return_pc||fault||window.bank_index!=14'h567||!window.write_protect)$fatal(1,"initial selector");
            for(k=0;k<calls;k=k+1)begin
                rc=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d",entry,reads_expected,media_mode,lease_mode,pending_lease_mode,patch_addr,patch_value,patch_mode,bad_write,inject,flip_read);
                if(rc!=11||reads_expected<0||reads_expected>16||media_mode<0||media_mode>2||patch_mode<0||patch_mode>2)$fatal(1,"call fixture");
                for(j=0;j<25;j=j+1)begin if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");localram[ra(1000+j)]=request[j];end
                for(j=0;j<17;j=j+1)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"want");
                if(media_mode==1)for(j=0;j<dir_sectors*256;j=j+1)if($fscanf(f,"%h",altered[j])!=1)$fatal(1,"bad media");
                if(lease_mode)for(j=0;j<5;j=j+1)begin if($fscanf(f,"%h",lease_words[j])!=1)$fatal(1,"lease");localram[ra(420+j)]=lease_words[j];end
                if(pending_lease_mode)for(j=0;j<5;j=j+1)if($fscanf(f,"%h",pending_words[j])!=1)$fatal(1,"pending lease");
                mounting=entry==1;
                if(mounting)begin
                    localram[ra(44)]=2;localram[ra(20)]=2;localram[ra(27)]=0;localram[ra(31)]=2;
                    for(j=0;j<5;j=j+1)localram[ra(45+j)]=header[j];
                end
                if(patch_addr!=0)localram[ra(patch_addr)]=localram[ra(patch_addr)]^patch_value;
                if(patch_mode==1)begin
                    if($fscanf(f,"%d %h",s,wordval)!=2)$fatal(1,"bank xor");
                    external[s]=external[s]^wordval;
                end
                if(patch_mode==2)begin
                    if($fscanf(f,"%d",records)!=1)$fatal(1,"bank replacement count");
                    for(j=0;j<records;j=j+1)begin if($fscanf(f,"%d %h",s,wordval)!=2)$fatal(1,"bank replacement");external[s]=wordval;end
                end
                if(mounting&&want[0]==1)begin
                    if($fscanf(f,"%d",count)!=1||count<0||count>256)$fatal(1,"expected bank count");
                    for(j=0;j<count*16;j=j+1)if($fscanf(f,"%h",expected_bank[j])!=1)$fatal(1,"expected bank record");
                end
                for(j=0;j<4096;j=j+1)saved_bank[j]=external[j];
                for(j=0;j<2304;j=j+1)cache[j]=localram[ra(6912+j)];
                prewrites=writes;scans=0;call_retires=retired;start(entry);run;
                while(pc===yield_pc&&!fault)begin
                    if(window.bank_index!=14'h567||!window.write_protect||localram[ra(447)]!==0)$fatal(1,"selector not restored at yield");
                    for(j=0;j<17;j=j+1)if(localram[ra(400+j)]!==0)$fatal(1,"premature result");
                    scans=scans+1;
                    if(scans>16||localram[ra(27)]!==1||localram[ra(28)]!==scans||localram[ra(29)]!==0||localram[ra(30)]!==0)$fatal(1,"unexpected sector request");
                    localram[ra(27)]=0;
                    if(media_mode==2)localram[ra(31)]=4;
                    else begin localram[ra(31)]=2;for(j=0;j<256;j=j+1)localram[ra(3840+j)]=media_mode==1?altered[(scans-1)*256+j]:original[(scans-1)*256+j];end
                    if(pending_lease_mode)for(j=0;j<5;j=j+1)localram[ra(420+j)]=pending_words[j];
                    for(j=0;j<25;j=j+1)localram[ra(1000+j)]=16'hdead;
                    start(3);run;
                end
                if(scans!=reads_expected)$fatal(1,"wrong sector count case %d call %d actual %d expected %d",i,k,scans,reads_expected);
                if(inject)begin
                    if(!fault||pc===return_pc||localram[ra(447)]!==1)$fatal(1,"expected actual bank fail-stop");
                    for(j=0;j<17;j=j+1)if(localram[ra(400+j)]!==0)$fatal(1,"partial output after fail-stop");
                end else begin
                    if(fault||pc!==return_pc||window.bank_index!=14'h567||!window.write_protect||localram[ra(447)]!==0)$fatal(1,"selector not restored at return case %d call %d",i,k);
                    for(j=0;j<17;j=j+1)if(localram[ra(400+j)]!==want[j])$fatal(1,"result mismatch case %d call %d word %d expected %h actual %h",i,k,j,want[j],localram[ra(400+j)]);
                    if(want[0]==1&&want[3]!=0)begin
                        if(localram[ra(44)]!==9)$fatal(1,"raw lookup status");
                        for(j=0;j<5;j=j+1)if(localram[ra(110+j)]!==want[12+j])$fatal(1,"raw metadata");
                        if(retired-call_retires>max_match)max_match=retired-call_retires;
                        if(cycles>max_match_cycles)max_match_cycles=cycles;
                    end else begin
                        if(localram[ra(44)]===9)$fatal(1,"stale lookup status");
                        for(j=0;j<5;j=j+1)if(localram[ra(110+j)]!==0)$fatal(1,"stale raw metadata");
                    end
                    if(want[0]==10)begin
                        if(localram[ra(245)]!==0||localram[ra(1041)]!==0)$fatal(1,"corrupt mount retained");
                        for(j=1200;j<1328;j=j+32)if(localram[ra(j)]!==0)$fatal(1,"stale handle retained");
                    end
                end
                if(!mounting)begin
                    if(writes!=prewrites)$fatal(1,"bank write during lookup");
                    for(j=0;j<4096;j=j+1)if(external[j]!==saved_bank[j])$fatal(1,"bank changed outside mount");
                    for(j=0;j<2304;j=j+1)if(localram[ra(6912+j)]!==cache[j])$fatal(1,"name cache changed outside mount");
                end
                if(mounting&&want[0]==1)begin
                    if(localram[ra(245)]!==count||writes-prewrites!=16*count)$fatal(1,"mount count/write mismatch");
                    for(j=0;j<count*16;j=j+1)if(external[j]!==expected_bank[j])$fatal(1,"record mismatch case %d word %d",i,j);
                    for(j=0;j<count;j=j+1)for(s=0;s<9;s=s+1)if(localram[ra(6912+9*j+s)]!==original[16*j+1+s])$fatal(1,"actual cache mismatch");
                end
                total_calls=total_calls+1;total_sectors=total_sectors+scans;
            end
        end
        if(max_match>=20000)$fatal(1,"lookup instruction budget");
        $display("PASS DOS1c actual synchronous CPU bank bridge/window relocated=%0d %0d calls, %0d directory sectors, %0d retired instructions, %0d/%0d external reads/writes, max match %0d instructions/%0d cycles, total cycles %0d",RELOCATED,total_calls,total_sectors,retired,reads,writes,max_match,max_match_cycles,total_cycles);
        $finish;
    end
endmodule

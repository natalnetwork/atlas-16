// Single-sector block protocol; simulated CPU and HPS, no media access.
`timescale 1ns/1ps
module tb_atlas_sector_transport;
    reg clk=0,rst=1;
    always #10 clk=~clk;
    reg cv=0,civ=0,ciw=0,hav=0,hv=0,hiv=0,hiw=0;
    reg [2:0] cmd=0;
    reg [1:0] action=0;
    reg [31:0] lba=0,arm_session=0,h_session=0,h_id=0;
    reg [7:0] ci=0,hi=0,h_err=0;
    reg [15:0] cw=0,hw=0;
    wire armed,busy,done,error,buffer_valid,staged,reject,cr,crv,har,req_valid,req_write,ar,hr,hrv;
    wire [7:0] error_code,host_error;
    wire [15:0] cd,hd;
    wire [31:0] req_session,req_id,req_lba;
    atlas_sector_transport dut(.clk(clk),.rst(rst),.cpu_cmd_valid(cv),.cpu_cmd(cmd),.cpu_lba(lba),
        .cpu_io_valid(civ),.cpu_io_write(ciw),.cpu_index(ci),.cpu_wdata(cw),.cpu_io_ready(cr),.cpu_rvalid(crv),.cpu_rdata(cd),
        .armed(armed),.busy(busy),.done(done),.error(error),.buffer_valid(buffer_valid),.staged(staged),.cpu_rejected(reject),
        .error_code(error_code),.host_error(host_error),.host_arm_valid(hav),.host_arm_session(arm_session),.host_arm_ready(har),
        .req_valid(req_valid),.req_write(req_write),.req_lba(req_lba),.req_session(req_session),.req_id(req_id),
        .host_action_valid(hv),.host_action(action),.host_session(h_session),.host_id(h_id),.host_action_ready(ar),.host_done_error(h_err),
        .host_io_valid(hiv),.host_io_write(hiw),.host_index(hi),.host_wdata(hw),.host_io_ready(hr),.host_rvalid(hrv),.host_rdata(hd));
    integer checks=0,i;
    reg [31:0] old_session,old_id;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s time=%t error=%h",msg,$time,error_code);end endtask
    task tick;begin @(posedge clk);#1;
        ck(!(crv&&hrv), "single shared SRAM cannot publish to both owners");
        ck((crv||cd==0)&&(hrv||hd==0), "invalid owner read data zero");
    end endtask
    task cpu_cmd(input[2:0] c,input[31:0] a);begin @(negedge clk);cv=1;cmd=c;lba=a;tick;@(negedge clk);cv=0;end endtask
    task arm(input[31:0] sess);begin @(negedge clk);hav=1;arm_session=sess;#1;ck(har,"arm accepted only idle/disarmed");tick;@(negedge clk);hav=0;ck(armed,"session armed");end endtask
    task cpu_write(input[7:0] index,input[15:0] value);begin @(negedge clk);civ=1;ciw=1;ci=index;cw=value;#1;ck(cr,"CPU stage permitted");tick;@(negedge clk);civ=0;end endtask
    task cpu_read(input[7:0] index,input[15:0] value,input logic allowed);begin @(negedge clk);civ=1;ciw=0;ci=index;#1;ck(cr===allowed,"CPU read ownership");tick;ck(crv===allowed&&(allowed?cd===value:cd==0),"CPU read exact/invalid zero");@(negedge clk);civ=0;end endtask
    task h_action(input[1:0] a,input[31:0] sess,id,input[7:0] code,input logic accepted);
        begin @(negedge clk);hv=1;action=a;h_session=sess;h_id=id;h_err=code;#1;ck(ar===accepted,"host action ID/ownership");tick;@(negedge clk);hv=0;end
    endtask
    task claim;begin ck(req_valid,"request queued");h_action(0,req_session,req_id,0,1);ck(!req_valid&&busy,"request claimed once");end endtask
    task h_write(input[7:0] index,input[15:0] value,input[31:0] sess,id,input logic allowed);
        begin @(negedge clk);hiv=1;hiw=1;hi=index;hw=value;h_session=sess;h_id=id;#1;ck(hr===allowed,"host write ID/direction");tick;ck(!hrv,"host write no read");@(negedge clk);hiv=0;end
    endtask
    task h_read(input[7:0] index,input[15:0] value,input[31:0] sess,id,input logic allowed);
        begin @(negedge clk);hiv=1;hiw=0;hi=index;h_session=sess;h_id=id;#1;ck(hr===allowed,"host read ID/direction");tick;ck(hrv===allowed&&(allowed?hd===value:hd==0),"host read exact/invalid zero");@(negedge clk);hiv=0;end
    endtask
    function automatic [15:0] wp(input [7:0] n);wp=16'hb800^{n,n^8'ha5};endfunction
    function automatic [15:0] rp(input [7:0] n);rp=16'h3100^{n^8'h77,n};endfunction
    task prepare_all;begin cpu_cmd(1,0);for(i=0;i<256;i=i+1)cpu_write(8'(i),wp(8'(i)));ck(staged,"all 256 distinct CPU words staged");end endtask
    initial begin
        repeat(3)tick;@(negedge clk);rst=0;tick;ck(!armed&&!busy&&!done&&!buffer_valid,"reset invalidates owners");
        cpu_cmd(2,32'h12);ck(done&&error&&error_code==1&&!req_valid,"unarmed read rejected terminal");cpu_cmd(0,0);
        arm(32'haabbccdd);
        cpu_cmd(1,0);for(i=0;i<255;i=i+1)cpu_write(8'(i),wp(8'(i)));cpu_write(0,wp(0));
        ck(!staged,"duplicate does not fill missing index");cpu_cmd(3,0);ck(done&&error&&error_code==2,"incomplete write stage never queued");cpu_cmd(0,0);
        prepare_all;cpu_cmd(3,32'h89abcdef);ck(req_valid&&req_write&&req_lba==32'h89abcdef&&req_session==32'haabbccdd&&req_id!=0,"immutable write request");
        old_session=req_session;old_id=req_id;cpu_cmd(2,32'h11111111);ck(reject&&req_lba==32'h89abcdef&&req_id==old_id,"busy command does not overwrite request");
        h_action(0,old_session,old_id+1,0,0);claim;
        h_write(0,16'hface,old_session,old_id,0);for(i=0;i<256;i=i+1)h_read(8'(i),wp(8'(i)),old_session,old_id,1);
        h_action(1,old_session,old_id,0,1);ck(done&&!error&&!buffer_valid,"full write completed, no readable stale buffer");cpu_cmd(0,0);
        cpu_cmd(2,32'h12345678);ck(req_valid&&!req_write&&req_id!=old_id,"new distinct read token");claim;
        h_action(1,old_session,old_id,0,0);h_write(7,16'hffff,old_session,old_id,0);
        old_session=req_session;old_id=req_id;
        cpu_read(0,0,0);h_read(0,0,old_session,old_id,0);
        for(i=255;i>=0;i=i-1)h_write(8'(i),rp(8'(i)),old_session,old_id,1);
        h_write(128,rp(128),old_session,old_id,1);h_action(1,old_session,old_id,0,1);
        ck(done&&!error&&buffer_valid,"read publishes only complete data");for(i=0;i<256;i=i+1)cpu_read(8'(i),rp(8'(i)),1);
        // Continuous CPU reads on adjacent clocks must not leak the other
        // owner's previously sampled data or repeat a stale word.
        @(negedge clk);civ=1;ciw=0;
        for(i=0;i<256;i=i+1)begin
            ci=8'(255-i);#1;ck(cr,"consecutive CPU request accepted");
            tick;ck(crv&&cd===rp(ci)&&!hrv&&hd==0,"consecutive registered RAM data");
            @(negedge clk);
        end
        civ=0;tick;ck(!crv&&cd==0,"read valid expires");
        cpu_cmd(0,0);cpu_read(0,0,0);
        // Missing data cannot be made complete by duplicate writes.
        cpu_cmd(2,1);claim;old_session=req_session;old_id=req_id;
        h_write(1,16'habcd,old_session,old_id,1);h_write(1,16'habcd,old_session,old_id,1);
        h_action(1,old_session,old_id,0,1);ck(done&&error&&error_code==4&&!buffer_valid,"early success is protocol error");cpu_read(1,0,0);cpu_cmd(0,0);
        // Explicit backend failure preserves code and hides partial sector.
        cpu_cmd(2,2);claim;h_write(1,16'hcafe,req_session,req_id,1);h_action(2,req_session,req_id,8'h55,1);
        ck(done&&error&&error_code==3&&host_error==8'h55&&!buffer_valid,"partial read backend error quarantined");cpu_cmd(0,0);
        cpu_cmd(2,3);old_session=req_session;old_id=req_id;cpu_cmd(4,0);ck(done&&error_code==5,"queued cancel safe");h_action(0,old_session,old_id,0,0);cpu_cmd(0,0);
        prepare_all;cpu_cmd(3,4);claim;old_session=req_session;old_id=req_id;cpu_cmd(4,0);
        ck(done&&error_code==6,"claimed write cancel explicitly uncertain");h_action(1,old_session,old_id,0,0);cpu_cmd(0,0);
        cpu_cmd(2,5);claim;old_session=req_session;old_id=req_id;cpu_cmd(4,0);ck(done&&error_code==5&&!buffer_valid,"claimed read cancel invalidates buffer");cpu_cmd(0,0);
        cpu_cmd(2,6);claim;old_session=req_session;old_id=req_id;
        @(negedge clk);rst=1;repeat(2)tick;@(negedge clk);rst=0;tick;ck(!armed&&!busy&&!buffer_valid,"reset discards ownership");
        arm(32'h11223344);cpu_cmd(2,7);claim;
        h_action(1,old_session,old_id,0,0);h_write(0,16'hdead,old_session,old_id,0);
        ck(busy&&!done&&req_session==32'h11223344,"old session cannot alter new transaction");
        h_action(2,req_session,req_id,8'h80,1);ck(done&&error&&!buffer_valid,"new session error");
        $display("PASS sector ownership/stream/ID/error/cancel %0d checks",checks);$finish;
    end
    initial begin #200000;$fatal(1,"sector transport timeout");end
endmodule

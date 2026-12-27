`timescale 1ns/1ps
// Real guest remote DMA + actual exclusive frame SRAM + TX snapshot.
// Test scheduler gates trusted peers; no command acceptance arbitration yet.
module tb_ne2000_tx_snapshot;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    logic start_valid=0,cancel_pending=0;
    wire start_ready,result_valid,read_ready,read_valid,read_error;
    logic result_ready=0,read_req=0;
    logic [15:0] read_index=0,start_tbcr=0;
    logic [7:0] start_tpsr=0;
    wire [7:0] read_byte;
    wire [15:0] frame_len;
    wire [1:0] result;
    wire [7:0] pstart,pstop,bnry,curr;
    wire frame_begin_valid,frame_end_valid,frame_begin_ready,frame_end_ready,frame_owned;
    wire frame_req_valid,frame_req_write,frame_req_ready,frame_rsp_valid,frame_rsp_error,frame_rsp_ready;
    wire [15:0] frame_addr;
    wire [7:0] frame_wdata,frame_rdata;
    logic gate_claim=1,gate_req=1,gate_rsp=1,inject_error=0;
    wire raw_claim_ready,raw_req_ready,raw_rsp_valid,raw_rsp_error;
    assign frame_begin_ready=raw_claim_ready&&gate_claim;
    assign frame_req_ready=raw_req_ready&&gate_req;
    assign frame_rsp_valid=raw_rsp_valid&&gate_rsp;
    assign frame_rsp_error=raw_rsp_error||inject_error;
    atlas_ne2000_tx_snapshot dut(.*);
    atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1)) nic(
        .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b1),.tx_snapshot_ok(1'b1),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b1),.tx_complete_ok(1'b1),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b1),.tx_end_valid(1'b1),
        .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b1),
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1),.clk(clk),.rst(rst),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
        .frame_begin_valid(frame_begin_valid&&gate_claim),.frame_begin_ready(raw_claim_ready),
        .frame_end_valid(frame_end_valid),.frame_end_ready(frame_end_ready),.frame_owned(frame_owned),
        .frame_req_valid(frame_req_valid&&gate_req),.frame_req_ready(raw_req_ready),.frame_req_write(frame_req_write),
        .frame_addr(frame_addr),.frame_wdata(frame_wdata),.frame_rsp_valid(raw_rsp_valid),.frame_rsp_error(raw_rsp_error),
        .frame_rdata(frame_rdata),.frame_rsp_ready(frame_rsp_ready&&gate_rsp),
        .frame_commit_valid(1'b0),.frame_commit_ready(),.frame_commit_next_page(8'b0),
        .frame_commit_status(8'b0),.frame_commit_count(16'b0),
        .frame_fault_valid(1'b0),.frame_fault_kind(2'b0),.frame_fault_ready(),
        .rx_pstart(pstart),.rx_pstop(pstop),.rx_bnry(bnry),.rx_curr(curr),
        .rx_station_mac(),.rx_allow_broadcast(),.rx_monitor(),.rx_started(),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted());
    always #5 clk=~clk;
    integer checks=0,frames=0,i,j,k,f,n,rows,st,sp,b,c,tx,len,flags,want,base;
    integer reads=0,accepted_rsp=0,claims=0,releases=0,wait_cycles;
    logic [7:0] expected_ram [0:16383],expected_frame[0:1513];
    logic prior_req;
    logic [15:0] held_address;
    string vectors;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"case %0d check %0d read %0d result %0d %s",frames,checks,reads,result,msg);
        else checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input [15:0] want_data);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(!rsp_error&&rsp_rdata===want_data&&!frame_owned,$sformatf("CPU port %h response %h wanted %h",port,rsp_rdata,want_data));
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task descriptor(input [15:0] address,count,input bit write_op,input bit words);
        cpu(1,0,14,words?1:0,0);cpu(1,0,8,{8'b0,address[7:0]},0);cpu(1,0,9,{8'b0,address[15:8]},0);
        cpu(1,0,10,{8'b0,count[7:0]},0);cpu(1,0,11,{8'b0,count[15:8]},0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0);
    endtask
    task configure;
        cpu(0,0,31,0,0);cpu(1,0,1,16'(st),0);cpu(1,0,2,16'(sp),0);cpu(1,0,3,16'(b),0);
        cpu(1,0,0,16'h61,0);cpu(1,0,7,16'(c),0);cpu(1,0,0,16'h22,0);
    endtask
    task observed_byte(input [15:0] idx,input bit err,input [7:0] value);
        @(negedge clk);read_req=1;read_index=idx;#1;ck(read_ready,"snapshot read ready");tick();
        ck(read_valid&&read_error==err&&read_byte===value,"indexed snapshot data");
        @(negedge clk);read_req=0;tick();ck(!read_valid,"read pulse");
    endtask
    always @(posedge clk) if(rst)prior_req=0;else begin
        if(frame_begin_valid&&frame_begin_ready)claims=claims+1;
        if(frame_end_valid&&frame_end_ready)begin ck(!raw_rsp_valid,"release only drained");releases=releases+1;end
        if(frame_owned)ck(!req_ready,"CPU excluded while owned");
        if(prior_req)ck(frame_req_valid&&frame_addr==held_address,"stable held packet read");
        prior_req=frame_req_valid&&!frame_req_ready;
        held_address=frame_addr;
        if(frame_req_valid&&frame_req_ready)begin
            ck(frame_owned&&!frame_req_write,"read-only leased packet port");
            ck(reads<len&&frame_addr==base+reads,"exact byte order/address");
            reads=reads+1;
        end
        if(frame_rsp_valid&&frame_rsp_ready)begin
            ck(frame_owned&&accepted_rsp<reads,"single response per read");
            ck(frame_rdata==expected_ram[base-16'h4000+accepted_rsp],"actual NIC bytes");
            accepted_rsp=accepted_rsp+1;
        end
        if(result_valid)ck(!frame_owned&&!start_ready,"result holds no packet lease");
    end
    initial begin
        prior_req=0;tick();@(negedge clk);rst=0;
        cpu(1,0,0,16'h22,0);descriptor(16'h4000,16'h4000,1,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=(i*73)^(i>>3)^8'hb5;
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0);
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        f=$fopen(vectors,"r");
        for(frames=0;frames<rows;frames=frames+1)begin
            n=$fscanf(f,"%h %h %h %h %h %h %h %h %h\n",st,sp,b,c,tx,len,flags,want,base);
            if(n!=9)$fatal(1,"bad header");
            gate_claim=0;gate_req=1;gate_rsp=1;inject_error=0;cancel_pending=0;
            reads=0;accepted_rsp=0;claims=0;releases=0;configure();
            if(want==1)for(j=0;j<len;j=j+1)expected_frame[j]=expected_ram[base-16'h4000+j];
            @(negedge clk);start_valid=1;start_tpsr=tx;start_tbcr=len;#1;ck(start_ready,"descriptor accepted");tick();
            @(negedge clk);start_valid=0;start_tbcr=65535;start_tpsr=0; // descriptor frozen
            repeat(3)tick();@(negedge clk);ck(!result_valid&&!frame_owned,"claim held");
            if(flags&1)cpu(1,0,3,16'h40,0); // current ring invalid after descriptor
            if(flags&2)cancel_pending=1;
            gate_claim=1;
            wait_cycles=0;
            while(!result_valid&&!((flags&8)&&accepted_rsp==3)&&!((flags&64)&&raw_rsp_valid))begin
                gate_req=(wait_cycles%5!=0);gate_rsp=(wait_cycles%7!=0)&&!(flags&64);
                inject_error=(flags&4)&&reads==3;
                if((flags&32)&&frame_owned)cancel_pending=1; // preclaim-only cancel contract
                tick();@(negedge clk);wait_cycles=wait_cycles+1;
                if(wait_cycles>15000)$fatal(1,"unbounded snapshot");
            end
            if(flags&(8|64))begin
                if(flags&8)ck(frame_owned&&reads==3&&accepted_rsp==3&&!result_valid,"mid-copy reset");
                else ck(frame_owned&&raw_rsp_valid&&reads==1&&accepted_rsp==0&&!result_valid,"reset with pending response");
                rst=1;tick();@(negedge clk);rst=0;#1;
                ck(!frame_owned&&!result_valid&&!read_valid&&start_ready,"reset discards partial snapshot");
                cpu(1,0,0,16'h22,0);
            end else if(flags&16)begin
                ck(result_valid&&result==1&&frame_len==len&&!frame_owned,"complete snapshot before reset");
                rst=1;tick();@(negedge clk);rst=0;#1;
                ck(!frame_owned&&!result_valid&&!read_valid&&start_ready,"reset discards staged snapshot");
                cpu(1,0,0,16'h22,0);
            end else begin
                ck(result_valid&&result==want&&frame_len==(want==1?len:0),"terminal status/length");
                ck(claims==(want!=2)&&releases==claims,"exclusive claim and release count");
                ck(reads==(want==1?len:want==3?3:0)&&accepted_rsp==reads,"exact byte count or no I/O");
                repeat(4)begin tick();ck(result_valid&&result==want&&!start_ready,"held completion");end
                if(want==1)begin
                    // Guest rewrites every byte after lease release but
                    // before consumer reads the immutable private stage.
                    descriptor(16'(base),16'(len),1,0);
                    for(j=0;j<len;j=j+1)begin
                        expected_ram[base-16'h4000+j]=expected_frame[j]^8'hff;
                        cpu(1,0,16,{8'b0,expected_ram[base-16'h4000+j]},0);
                    end
                    for(j=0;j<len;j=j+1)observed_byte(16'(j),0,expected_frame[j]);
                    observed_byte(16'(len),1,0);observed_byte(16'h0800,1,0);observed_byte(16'hffff,1,0);
                end else begin
                    @(negedge clk);read_req=1;read_index=0;#1;ck(!read_ready,"rejected snapshot unreadable");tick();
                    ck(!read_valid,"no private read after rejection");@(negedge clk);read_req=0;
                end
                @(negedge clk);result_ready=1;read_req=1;read_index=0;start_valid=1;#1;
                ck(!read_ready&&!start_ready,"release wins read and replacement");tick();
                ck(start_ready&&!read_valid&&!result_valid,"stage released");
                @(negedge clk);result_ready=0;read_req=0;start_valid=0;
            end
            gate_req=1;gate_rsp=1;gate_claim=1;cancel_pending=0;inject_error=0;
            // All NIC SRAM bytes must only have changed by explicit CPU DMA.
            descriptor(16'h4000,16'h4000,0,1);
            for(i=0;i<8192;i=i+1)cpu(0,1,16,0,{expected_ram[2*i+1],expected_ram[2*i]});
        end
        $display("PASS TX snapshot %0d frames %0d checks, full packet SRAM compared after each",rows,checks);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule

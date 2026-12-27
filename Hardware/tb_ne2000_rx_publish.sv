`timescale 1ns/1ps
// Actual staging + writer + probe SRAM and register publication.
// CPU programs geometry/filter; test fixture controls admission and stalls.
module tb_ne2000_rx_publish #(parameter ENABLE_FAULT=0);
    logic clk=0,rst=1,abort_frame=0,start_valid=0,byte_valid=0,byte_last=0;
    logic [15:0] start_len;
    wire [47:0] station_mac;
    wire allow_broadcast,monitor,rx_started;
    logic [47:0] saved_mac;
    logic saved_ab,saved_mon;
    always @(posedge clk) if(start_valid&&start_ready)begin
        saved_mac<=station_mac;saved_ab<=allow_broadcast;saved_mon<=monitor;
    end
    logic [7:0] byte_data;
    wire start_ready,byte_ready,stage_valid,stage_ready,stage_read_req,stage_read_ready,stage_read_valid,stage_read_error;
    wire raw_stage_read_error;
    logic inject_stage_error=0;
    assign stage_read_error=raw_stage_read_error||inject_stage_error;
    wire [1:0] stage_result;
    wire [15:0] stage_len,stage_read_index;
    wire [7:0] stage_status,stage_read_byte;
    wire [31:0] stage_fcs;
    atlas_ne2000_rx_stage stage(.clk(clk),.rst(rst),.abort_frame(abort_frame),
        .start_valid(start_valid),.start_ready(start_ready),.start_len(start_len),
        .station_mac(station_mac),.allow_broadcast(allow_broadcast),.monitor(monitor),
        .byte_valid(byte_valid),.byte_ready(byte_ready),.byte_last(byte_last),.byte_data(byte_data),
        .result_valid(stage_valid),.result_ready(stage_ready),.result(stage_result),.frame_len(stage_len),
        .receive_status(stage_status),.fcs(stage_fcs),.read_req(stage_read_req),.read_index(stage_read_index),
        .read_ready(stage_read_ready),.read_valid(stage_read_valid),.read_error(raw_stage_read_error),.read_byte(stage_read_byte));

    wire [7:0] pstart,pstop,bnry,curr;
    wire filter_unchanged=saved_mac==station_mac&&saved_ab==allow_broadcast&&saved_mon==monitor;
    logic cancel_pending=0;
    wire frame_begin_valid,frame_end_valid,frame_begin_ready,frame_end_ready,frame_owned;
    wire frame_req_valid,frame_req_write,frame_req_ready,frame_rsp_valid,frame_rsp_error,frame_rsp_ready;
    wire [15:0] frame_addr;
    wire [7:0] frame_wdata,frame_rdata;
    wire commit_valid,done_valid;
    logic gate_commit=0,done_ready=0;
    wire raw_commit_ready; wire commit_ready=raw_commit_ready&&gate_commit;
    wire [7:0] commit_next_page,commit_status;
    wire [15:0] commit_count;
    wire [2:0] done_result;
    // Force request/response stalls by gating both sides of each transfer.
    logic gate_req=1,gate_rsp=1,inject_error=0,gate_claim=1;
    wire raw_req_ready,raw_rsp_valid,raw_rsp_error,raw_begin_ready;
    assign frame_req_ready=raw_req_ready&&gate_req;
    assign frame_rsp_valid=raw_rsp_valid&&gate_rsp;
    assign frame_rsp_error=raw_rsp_error||inject_error;
    assign frame_begin_ready=raw_begin_ready&&gate_claim;

    logic suppress_fault=0,gate_fault=0;
    wire fault_valid,raw_fault_ready;
    wire fault_ready=raw_fault_ready&&gate_fault;
    wire [1:0] fault_kind;
    atlas_ne2000_rx_writer #(.ENABLE_FAULT(ENABLE_FAULT)) writer(.*);
    logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1)) nic(
        .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b1),.tx_snapshot_ok(1'b1),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b1),.tx_complete_ok(1'b1),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b1),.tx_end_valid(1'b1),
        .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b1),
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1),.clk(clk),.rst(rst),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
        .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
        .frame_begin_valid(frame_begin_valid&&gate_claim),.frame_begin_ready(raw_begin_ready),
        .frame_end_valid(frame_end_valid),.frame_end_ready(frame_end_ready),.frame_owned(frame_owned),
        .frame_req_valid(frame_req_valid&&gate_req),.frame_req_ready(raw_req_ready),
        .frame_req_write(frame_req_write),.frame_addr(frame_addr),.frame_wdata(frame_wdata),
        .frame_rsp_valid(raw_rsp_valid),.frame_rsp_error(raw_rsp_error),.frame_rdata(frame_rdata),
        .frame_rsp_ready(frame_rsp_ready&&gate_rsp),
        .frame_fault_valid(fault_valid&&gate_fault),.frame_fault_kind(fault_kind),.frame_fault_ready(raw_fault_ready),.frame_commit_valid(commit_valid&&gate_commit),.frame_commit_ready(raw_commit_ready),
        .frame_commit_next_page(commit_next_page),.frame_commit_status(commit_status),.frame_commit_count(commit_count),
        .rx_pstart(pstart),.rx_pstop(pstop),.rx_bnry(bnry),.rx_curr(curr),
        .rx_station_mac(station_mac),.rx_allow_broadcast(allow_broadcast),.rx_monitor(monitor),.rx_started(rx_started),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted());

    always #5 clk=~clk;
    integer checks=0,frames=0,i,j,k,f,n,rows,len,expect_result,expect_next,expect_status,expect_count,flags;
    integer a,b,c,d,byte_count,addr,commits=0,writes=0,reads=0,commit_held,fault_held,faults=0,expected_irq_bits;
    logic [7:0] payload [0:1513],expected_ram [0:16383],expected_packet[0:1521];
    logic [7:0] pattern;
    logic prior_req,prior_fault;
    logic [1:0] held_fault;
    logic [23:0] held_req;
    string vectors;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"frame %0d byte %0d check %0d %s addr=%h result=%d",frames,j,checks,msg,frame_addr,done_result);
        else checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input [15:0] want);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(!rsp_error&&rsp_rdata===want&&!frame_owned,"CPU port response");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task bad_write(input [4:0] port,input [7:0] data);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=port;req_wdata={8'b0,data};rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        ck(rsp_valid&&rsp_error&&rsp_rdata==0,"forbidden active configuration");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
    endtask
    task configure;
        cpu(0,0,31,0,0); // reset registers, preserve SRAM
        cpu(1,0,0,16'h21,0);
        cpu(1,0,1,(flags&4)?16'h40:16'(a),0);
        cpu(1,0,2,16'(b),0);cpu(1,0,3,16'(c),0);cpu(1,0,12,4,0);
        cpu(1,0,0,16'h61,0);
        cpu(1,0,1,2,0);cpu(1,0,2,8'h41,0);cpu(1,0,3,8'h54,0);
        cpu(1,0,4,8'h16,0);cpu(1,0,5,0,0);cpu(1,0,6,1,0);cpu(1,0,7,16'(d),0);
        cpu(1,0,0,16'h22,0);cpu(1,0,15,(frames%2)?(ENABLE_FAULT?16'h15:16'h01):0,0);
        bad_write(1,8'h7f);bad_write(2,8'h7f);bad_write(12,8'h02);
        cpu(1,0,0,16'h62,0);bad_write(7,8'h43);cpu(1,0,0,16'h22,0);
        cpu(0,0,3,0,16'(c));cpu(0,0,12,0,0);cpu(0,0,7,0,0);
        ck(pstart==((flags&4)?8'h40:8'(a))&&pstop==b&&bnry==c&&curr==d&&rx_started,"actual geometry");
        ck(station_mac==48'h024154160001&&allow_broadcast&&!monitor,"actual filter");
    endtask
    task descriptor(input [15:0] addr,count,input bit write_op);
        cpu(1,0,14,1,0);cpu(1,0,8,{8'b0,addr[7:0]},0);cpu(1,0,9,{8'b0,addr[15:8]},0);
        cpu(1,0,10,{8'b0,count[7:0]},0);cpu(1,0,11,{8'b0,count[15:8]},0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0);
    endtask
    task send_payload;
        @(negedge clk);start_valid=1;start_len=len;
        #1;ck(start_ready,"stage start");tick();@(negedge clk);start_valid=0;
        for(j=0;len>=60&&j<len-((flags&16)?1:0);j=j+1)begin
            byte_valid=1;byte_last=j==len-1-((flags&16)?1:0);byte_data=payload[j];
            if(ENABLE_FAULT&&(flags&272)==272&&j==10)begin
                abort_frame=1;#1;ck(!byte_ready,"explicit abort wins simultaneous byte");tick();
                @(negedge clk);abort_frame=0;j=len;
            end else begin
                #1;ck(byte_ready,"stage byte");tick();@(negedge clk);
            end
        end
        byte_valid=0;byte_last=0;
        ck(stage_valid,"staged complete frame");
    endtask
    always @(posedge clk) if(rst)begin prior_req=0;prior_fault=0;end else begin
        if(frame_owned)ck(!req_ready,"CPU blocked while lease owned");
        if(prior_req)ck(frame_req_valid&&{frame_addr,frame_wdata}===held_req,"stable stalled write");
        prior_req=frame_req_valid&&!frame_req_ready;
        held_req={frame_addr,frame_wdata};
        if(frame_req_valid&&frame_req_ready)begin
            ck(frame_owned&&frame_req_write,"owned byte write only");
            ck(writes<byte_count,"no extra bytes");
            ck(frame_addr==addr[15:0]&&frame_wdata===expected_packet[writes],"exact address/header/payload/FCS order");
            expected_ram[addr-16'h4000]=frame_wdata;
            writes=writes+1;
            addr=addr+1;
            if(addr==(b<<8))addr=a<<8;
        end
        if(stage_read_req&&stage_read_ready)begin
            ck(stage_read_index==reads,"single ordered staging read");
            reads=reads+1;
        end
        if(commit_valid)begin
            ck(frame_owned&&writes==byte_count,"commit only after all writes accepted");
            ck(!raw_rsp_valid,"commit only after all responses drained");
            ck(commit_next_page==expect_next&&commit_status==expect_status&&commit_count==expect_count,"commit metadata");
            if(commit_ready)begin
                ck(curr==d&&!irq&&nic.rsr==0&&!nic.isr[0],"no metadata/IRQ before commit");
                commits=commits+1;
                #1;ck(curr==expect_next&&nic.rsr==expect_status&&nic.isr[0]&&irq==(frames%2),"atomic CURR, RSR, PRX and masked IRQ");
            end else ck(curr==d&&!irq&&nic.rsr==0&&!nic.isr[0],"commit held, no early publication");
        end
        if(prior_fault)ck(fault_valid&&fault_kind==held_fault,"held fault descriptor stable");
        prior_fault=fault_valid&&!fault_ready;held_fault=fault_kind;
        if(fault_valid)begin
            ck(ENABLE_FAULT&&frame_owned&&!frame_req_valid&&!commit_valid&&!raw_rsp_valid&&writes==0&&reads==0,"fault lease exclusive and no byte I/O");
            ck((expect_result==0&&fault_kind==1)||(expect_result==3&&fault_kind==2),"fault reason");
            ck(nic.isr==0&&nic.rsr==0&&curr==d&&!irq,"no early fault metadata");
            if(fault_ready)begin
                faults=faults+1;
                #1;ck(nic.isr==expected_irq_bits&&nic.rsr==0&&curr==d&&irq==(frames%2),"atomic fault event");
            end
        end
        if(done_valid)ck(!frame_owned&&!stage_valid,"done after release and stage consumption");
    end
    initial begin
        prior_req=0;prior_fault=0;tick();@(negedge clk);rst=0;
        cpu(1,0,0,16'h22,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=(i*73)^(i>>3)^8'hb5;
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0);
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        f=$fopen(vectors,"r");
        for(frames=0;frames<rows;frames=frames+1)begin
            n=$fscanf(f,"%h %h %h %h %h %h %h %h %h %h %h\n",a,b,c,d,len,expect_result,expect_next,expect_status,expect_count,byte_count,flags);
            if(n!=11)$fatal(1,"bad header");
            for(j=0;j<len;j=j+1)begin
                if($fscanf(f,"%h",k)!=1)$fatal(1,"payload");payload[j]=k;
            end
            for(j=0;j<byte_count;j=j+1)begin
                if($fscanf(f,"%h",k)!=1)$fatal(1,"expected packet");expected_packet[j]=k;
            end
            @(negedge clk);
            addr=d<<8;
            writes=0;reads=0;commits=0;commit_held=0;faults=0;fault_held=0;
            suppress_fault=ENABLE_FAULT&&(flags&256)!=0;
            expected_irq_bits=expect_result==7?1:ENABLE_FAULT&&expect_result==3?16:
                ENABLE_FAULT&&expect_result==0&&!suppress_fault?4:0;
            gate_claim=0;gate_req=1;gate_rsp=1;gate_commit=0;gate_fault=0;inject_error=0;cancel_pending=0;
            configure();
            send_payload();
            // The ring geometry is sampled only after ownership, not before.
            if(flags&4)begin
                cpu(1,0,0,16'h21,0);cpu(1,0,1,16'(a),0);cpu(1,0,0,16'h22,0);
            end
            if(ENABLE_FAULT&&(flags&1024))cpu(1,0,3,16'h40,0);
            // Stalled lease allows a pre-claim cancellation without touching RAM.
            repeat(3)tick();@(negedge clk);
            if(flags&2)cancel_pending=1;
            if(flags&1)begin
                cpu(1,0,0,16'h62,0);cpu(1,0,6,2,0);cpu(1,0,0,16'h22,0);
                ck(!filter_unchanged,"actual changed filter detected");
            end
            gate_claim=1;
            for(i=0;i<30000&&!done_valid&&!((flags&32)&&writes==3)&&!((flags&64)&&commit_valid)&&!((flags&512)&&fault_held>=4);i=i+1)begin
                gate_req=(i%5!=0);gate_rsp=(i%7!=0);
                if(commit_valid)commit_held=commit_held+1;
                gate_commit=commit_held>=4&&!(flags&64);
                if(fault_valid)fault_held=fault_held+1;
                gate_fault=fault_held>=4&&!(flags&512);
                // Inject an error on the third accepted byte's held response.
                inject_error=(flags&8)&&writes==3;
                inject_stage_error=(flags&128)&&reads==1;
                tick();@(negedge clk);
            end
            if(flags&608)begin
                ck(commits==0&&faults==0&&frame_owned&&!done_valid,"reset before publication");
                ck(writes==((flags&32)?3:byte_count),"reset point exact");
                if(flags&512)ck(fault_held>=4&&fault_valid&&!irq&&nic.isr==0,"reset held uncommitted fault");
                rst=1;tick();@(negedge clk);rst=0;#1;
                ck(!frame_owned&&!commit_valid&&!fault_valid&&!done_valid&&!stage_valid&&start_ready&&!irq&&curr==0,"shared reset cancels writer and lease");
                cpu(1,0,0,16'h22,0);
            end else begin
            ck(done_valid&&done_result==expect_result,"terminal result");
            ck(commits==(expect_result==7),"exactly one successful publication");
            ck(faults==(expected_irq_bits==4||expected_irq_bits==16),"exactly one fault or none");
            if(faults)ck(fault_held>=4,"fault held before publication");
            ck(writes==((flags&8)?3:(flags&128)?4:byte_count),"complete write or immediate rejection");
            if(expect_result==7)ck(reads==len&&commit_held>=4,"all bytes read and commit held");
            if(expect_result!=7&&!(flags&136))ck(reads==0,"reject before reading");
            if(flags&128)ck(reads==1,"read fault terminated at first payload byte");
            repeat(4)begin tick();ck(done_valid&&done_result==expect_result,"held done under backpressure");end
            @(negedge clk);done_ready=1;tick();@(negedge clk);done_ready=0;
            ck(!done_valid&&start_ready,"reusable after completion");
            // CPU observes actual published registers, not fixture metadata.
            cpu(1,0,0,16'h62,0);cpu(0,0,7,0,expect_result==7?16'(expect_next):16'(d));
            cpu(1,0,0,16'h22,0);cpu(0,0,12,0,expect_result==7?16'(expect_status):0);
            cpu(0,0,7,0,16'(expected_irq_bits));
            cpu(1,0,15,16'(expected_irq_bits),0);ck(irq==(expected_irq_bits!=0),"unmask preserved event");
            cpu(1,0,7,2,0);ck(irq==(expected_irq_bits!=0),"unrelated ACK retains event");
            cpu(1,0,7,16'(expected_irq_bits),0);ck(!irq,"event W1C");cpu(0,0,7,0,0);
            end
            gate_req=1;gate_rsp=1;gate_claim=1;inject_error=0;inject_stage_error=0;cancel_pending=0;
            // Independent CPU remote-DMA observation: compare every word,
            // including protected boundary, TX partition and untouched bytes.
            descriptor(16'h4000,16'h4000,0);
            for(i=0;i<8192;i=i+1)cpu(0,1,16,0,{expected_ram[2*i+1],expected_ram[2*i]});
        end
        $display("PASS receive register publication (fault=%0d) %0d frames %0d checks, full packet SRAM compared after each",ENABLE_FAULT,rows,checks);
        $finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule

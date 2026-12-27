`timescale 1ns/1ps
// Real single synthesizable RX front end; no direct control of internals.
// CPU-port observations and independent expected packet bytes.
module tb_ne2000_rx_frontend;
    logic clk=0,rst=1,abort_frame=0,start_valid=0,byte_valid=0,byte_last=0;
    logic [15:0] start_len=0;
    logic [7:0] byte_data=0;
    wire start_ready,byte_ready,done_valid;
    logic done_ready=0;
    wire [3:0] done_result;
    logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    // Exercise the exact same RX contract in default and opt-in mode.
    parameter ENABLE_TX=0;
    wire tx_result_valid,tx_read_ready,tx_read_valid,tx_read_error,tx_complete_ready,tx_complete_accepted;
    wire [1:0] tx_result;
    wire [15:0] tx_frame_len;
    wire [7:0] tx_read_byte;
    wire [63:0] tx_result_ticket;
    atlas_ne2000_rx_frontend #(.SOURCE_IDLE_CYCLES(64),.CLAIM_WAIT_CYCLES(16),.ENABLE_TX(ENABLE_TX),.TX_CLAIM_WAIT_CYCLES(16)) dut(
        .host_admit(1'b1),.host_abort_valid(1'b0),.host_abort_ticket(64'b0),
        .host_pending(),.host_cancel(),.host_ticket(),.host_drained(),.host_abort_ready(),.host_abort_accepted(),
        .tx_result_ready(1'b1),.tx_read_req(1'b0),.tx_read_index(16'b0),
        .tx_complete_valid(1'b0),.tx_complete_ok(1'b0),.tx_complete_ticket(64'b0),.*);
    always #5 clk=~clk;
    integer checks=0,frames=0,i,j,k,f,n,rows,len,expect_result,expect_next,expect_status,expect_count,flags;
    integer a,b,c,d,byte_count,addr,commits=0,writes=0,reads=0,terminal_wait;
    integer prior_rsr=0,prior_isr=0,want_rsr,want_isr,event_bits;
    logic [7:0] payload [0:1514],expected_ram [0:16383],expected_packet[0:1521];
    string vectors;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"frame %0d byte %0d check %0d %s result=%d",frames,j,checks,msg,done_result);
        else checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input [15:0] want);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(!rsp_error&&rsp_rdata===want&&!dut.frame_owned,$sformatf("CPU port response port=%h wr=%b want=%h got=%h err=%b",port,wr,want,rsp_rdata,rsp_error));
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task configure;
        cpu(0,0,31,0,0);
        cpu(1,0,0,16'h21,0);
        cpu(1,0,1,16'(a),0);
        cpu(1,0,2,16'(b),0);cpu(1,0,3,(flags&4)?16'(d):16'(c),0);cpu(1,0,12,(flags&262144)?16'h20:16'h04,0);
        cpu(1,0,0,16'h61,0);
        cpu(1,0,1,2,0);cpu(1,0,2,8'h41,0);cpu(1,0,3,8'h54,0);
        cpu(1,0,4,8'h16,0);cpu(1,0,5,0,0);cpu(1,0,6,1,0);cpu(1,0,7,16'(d),0);
        cpu(1,0,0,16'h22,0);cpu(1,0,15,(frames%2)?16'h15:0,0);
    endtask
    task descriptor(input [15:0] address,count,input bit write_op);
        cpu(1,0,14,1,0);cpu(1,0,8,{8'b0,address[7:0]},0);cpu(1,0,9,{8'b0,address[15:8]},0);
        cpu(1,0,10,{8'b0,count[7:0]},0);cpu(1,0,11,{8'b0,count[15:8]},0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0);
    endtask
    task send_payload;
        @(negedge clk);start_valid=1;start_len=len;
        if(flags&2097152)abort_frame=1;
        if(flags&4096)begin req_valid=1;req_write=0;req_word=0;req_port=0;req_wdata=0;end
        #1;ck(start_ready,"descriptor accepted");
        if(flags&4096)ck(req_ready,"CPU takes coincident request");
        tick();@(negedge clk);start_valid=0;abort_frame=0;
        if(flags&4096)begin
            req_valid=0;#1;ck(rsp_valid&&!rsp_error&&rsp_rdata==16'h22,"CPU wins admission race");
            rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        end
        // A stopped, busy, invalid geometry or invalid length descriptor
        // produces a completion without accepting any payload.
        if(expect_result==8||expect_result==9||(expect_result==2&&!(flags&65536))||len<60||len>1514)begin
            byte_valid=1;byte_data=8'hee;#1;ck(!byte_ready,"reject descriptor before payload");tick();
            @(negedge clk);byte_valid=0;
        end else begin : send_loop
            for(j=0;j<len-((flags&16)?1:0);j=j+1)begin
                if(j==6)begin
                    // All changes occur through the guest register port.
                    if(flags&1)begin
                        cpu(1,0,0,16'h62,0);cpu(1,0,6,2,0);cpu(1,0,0,16'h22,0);
                    end
                    if(flags&(2|2048))descriptor(16'h4000,16'd2,0);
                    if(flags&4)cpu(1,0,3,16'(c),0);
                    if(flags&65536)cpu(1,0,3,16'h40,0);
                    if(flags&1024)begin repeat(63)tick();@(negedge clk);end
                    if(flags&8)begin repeat(67)tick();@(negedge clk);disable send_loop;end
                    if(flags&32)begin cpu(1,0,0,16'h21,0);cpu(1,0,0,16'h22,0);disable send_loop;end
                    if(flags&512)begin
                        abort_frame=1;byte_valid=1;#1;ck(!byte_ready,"abort wins byte");tick();
                        @(negedge clk);abort_frame=0;byte_valid=0;disable send_loop;end
                end
                byte_valid=1;byte_last=j==len-1-((flags&16)?1:0);byte_data=payload[j];
                #1;ck(byte_ready,"source accepted byte");tick();@(negedge clk);
                byte_valid=0;byte_last=0;
                if(j%17==0)begin repeat(2)tick();@(negedge clk);end
            end
        end
        byte_valid=0;byte_last=0;
    endtask
    always @(posedge clk) if(!rst)begin
        if ({tx_result_valid,tx_result,tx_frame_len,tx_result_ticket,tx_read_ready,
             tx_read_valid,tx_read_error,tx_read_byte,tx_complete_accepted} !== 0)
            $fatal(1,"unintended TX exposure without guest TXP");
        if(!ENABLE_TX&&tx_complete_ready!==1'b0)$fatal(1,"disabled TX completion port");
        if(dut.frame_owned)ck(!req_ready,"CPU blocked while lease owned");
        if(dut.frame_req_valid&&dut.frame_req_ready)begin
            ck(dut.frame_owned&&dut.frame_req_write,"owned byte write only");
            ck(writes<byte_count,"no extra bytes");
            ck(dut.frame_addr==addr[15:0]&&dut.frame_wdata===expected_packet[writes],"exact address/header/payload/FCS order");
            expected_ram[addr-16'h4000]=dut.frame_wdata;
            writes=writes+1;addr=addr+1;
            if(addr==(b<<8))addr=a<<8;
        end
        if(dut.stage_read_req&&dut.stage_read_ready)begin
            ck(dut.stage_read_index==reads,"single ordered staging read");
            reads=reads+1;
        end
        if(dut.commit_valid&&dut.commit_ready)begin
            ck(dut.frame_owned&&writes==byte_count&&!dut.frame_rsp_valid,"complete drained commit");
            ck(dut.commit_next_page==expect_next&&dut.commit_status==expect_status&&dut.commit_count==expect_count,"commit descriptor");
            commits=commits+1;
        end
        if(done_valid)ck(!dut.frame_owned&&!start_ready&&!byte_ready,"completion owns ingress until consumed");
    end
    initial begin
        tick();@(negedge clk);rst=0;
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
            @(negedge clk);addr=d<<8;writes=0;reads=0;commits=0;
            if(flags&32768)begin
                cpu(1,0,7,8'h40,0); // clear prior DMA completion only
                cpu(0,0,12,0,16'(prior_rsr)); // prior RSR retained, no reset
                cpu(1,0,0,16'h62,0);cpu(0,0,7,0,16'(d));cpu(1,0,0,16'h22,0);
                cpu(1,0,3,16'(c),0);
            end else begin configure();prior_rsr=0;prior_isr=0;end
            event_bits=expect_result==7?1:expect_result==3?16:expect_result==0&&!(flags&512)?4:0;
            want_isr=prior_isr|event_bits;
            want_rsr=event_bits==1?expect_status:event_bits==4?0:prior_rsr;
            if(flags&128)descriptor(16'h4000,16'd2,0);
            if(flags&256)cpu(1,0,0,16'h21,0);
            send_payload();
            if(flags&(2048|131072))cpu(1,0,0,(flags&131072)?16'h21:16'h22,0); // claim recovers within timeout
            terminal_wait=0;
            while(!done_valid&&!((flags&64)&&writes==3))begin
                tick();terminal_wait=terminal_wait+1;
                // Once leased, a source abort cannot interrupt the writer.
                if(flags&8192)begin @(negedge clk);abort_frame=dut.frame_owned;end
                if(terminal_wait>10000)$fatal(1,"unbounded completion");
                @(negedge clk);
            end
            if(flags&64)begin
                ck(commits==0&&dut.frame_owned&&!done_valid,"reset before publication");
                rst=1;tick();@(negedge clk);rst=0;#1;
                ck(!dut.frame_owned&&!done_valid&&start_ready&&!irq,"shared reset discards partial ingress");
                cpu(1,0,0,16'h22,0);
            end else if(flags&(16384|524288))begin
                ck(done_valid&&done_result==expect_result&&commits==(expect_result==7)&&writes==byte_count,"completed before shared reset");
                rst=1;tick();@(negedge clk);rst=0;#1;
                ck(!dut.frame_owned&&!done_valid&&start_ready&&!irq,"held result reset");
                cpu(0,0,7,0,16'h80);cpu(0,0,12,0,0);
                cpu(1,0,0,16'h22,0);prior_rsr=0;prior_isr=0;
            end else begin
                ck(done_valid&&done_result==expect_result,"terminal result");
                ck(irq==((want_isr!=0)&&((flags&32768)!=0||(frames%2)!=0)),"actual masked IRQ at completion");
                ck(commits==(expect_result==7),"publication policy");
                ck(writes==byte_count,"exact writes or no mutation");
                if(expect_result==7)ck(reads==len,"all frame bytes read");
                else ck(reads==0,"reject before reading");
                if(flags&2)ck(terminal_wait<=22,"claim cancellation bound");
                repeat(4)begin tick();ck(done_valid&&done_result==expect_result&&!start_ready,"held completion");end
                @(negedge clk);start_valid=1;start_len=60;done_ready=1;#1;
                ck(!start_ready,"cannot replace result in same edge");tick();
                @(negedge clk);start_valid=0;done_ready=0;#1;ck(!done_valid&&start_ready,"reusable");
                // Abort deliberately busy DMA, or leave stopped state.
                if(flags&(2|128|256|131072))cpu(1,0,0,16'h22,0);
                cpu(1,0,0,16'h62,0);cpu(0,0,7,0,expect_result==7?16'(expect_next):16'(d));
                cpu(1,0,0,16'h22,0);cpu(0,0,12,0,16'(want_rsr));
                cpu(0,0,7,0,16'(want_isr));
                cpu(1,0,15,16'h15,0);ck(irq==(want_isr!=0),"IRQ masked then enabled");
                cpu(1,0,7,2,0);ck(irq==(want_isr!=0),"unrelated ACK does not clear receive events");
                prior_rsr=want_rsr;prior_isr=want_isr;
                if(!(flags&1048576))begin
                    cpu(1,0,7,1,0);prior_isr=prior_isr&~1;ck(irq==(prior_isr!=0),"PRX W1C independent");
                    cpu(1,0,7,16,0);prior_isr=prior_isr&~16;ck(irq==(prior_isr!=0),"OVW W1C independent");
                    cpu(1,0,7,4,0);prior_isr=prior_isr&~4;ck(!irq,"RXE W1C independent");
                end
            end
            abort_frame=0;descriptor(16'h4000,16'h4000,0);
            for(i=0;i<8192;i=i+1)cpu(0,1,16,0,{expected_ram[2*i+1],expected_ram[2*i]});
        end
        $display("PASS production receive front end %0d frames %0d checks, full packet SRAM compared after each",rows,checks);
        $finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule

// Independent logical SDRAM command fixture for the XSD v2.5 worker.
// SDRAM read data is supplied to the command client at READ+CL+2
// (PHY register contract), not a physical nanosecond IO model.
`timescale 1ns/1ps
module tb_xsd_transfer;
    reg clk=0,rst=1,grant=1,req_valid=0,req_write=0,rsp_ready=0;
    always #10 clk=~clk;
    reg [25:0] req_addr=0;
    reg [15:0] req_wdata=0,dq_sample=16'hxxxx;
    reg [5:0] req_len=0;
    wire req_ready,rsp_valid,rsp_last,rsp_error,busy,chip,dq_oe;
    wire [2:0] cmd;
    wire [12:0] addr;
    wire [1:0] bank;
    wire [15:0] rsp_data,dq_out;
    atlas_xsd_transfer dut(.clk(clk),.rst(rst),.traffic_allowed(grant),.traffic_busy(busy),
        .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
        .cmd(cmd),.chip(chip),.addr(addr),.bank(bank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
    localparam [2:0] NOP=3'b111,ACT=3'b011,READ=3'b101,WRITE=3'b100,PRE=3'b010;
    integer tick=0,checks=0,act_tick=-99,pre_tick=-99,write_tick=-99,rd_first=-99,busy_age=0,max_busy=0;
    integer n_write=0,reads=0,writes=0,acts=0,pres=0,i,j;
    reg opened=0, active_chip=0;
    reg [1:0] active_bank=0;
    reg [12:0] active_row=0;
    reg [25:0] read_base=0, expected_burst=0, expected_write_addr=0;
    reg [15:0] expected_write_data=0;
    reg [25:0] written_addr[0:127];
    reg [15:0] written_data[0:127];
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s tick=%0d cmd=%b addr=%h",msg,tick,cmd,addr); end
    endtask
    function automatic [15:0] memory_value(input [25:0] wordaddr);
        integer k;
        reg [15:0] v;
        begin
            v=wordaddr[15:0] ^ {wordaddr[25:16],6'h2d} ^ 16'h519b;
            for(k=0;k<n_write;k=k+1)
                if(written_addr[k]==wordaddr) v=written_data[k];
            memory_value=v;
        end
    endfunction
    always @(posedge clk) begin
        if(rst) begin
            tick=0; act_tick=-99; pre_tick=-99; write_tick=-99; rd_first=-99;
            opened=0; n_write=0; busy_age=0; dq_sample<=16'hxxxx;
            #1; ck(!busy&&!dq_oe&&!rsp_valid&&cmd==NOP&&!req_ready,"reset benign");
        end else begin
            tick=tick+1;
            // Model schedules first registered data after CL plus one clock; these
            // registered values arrive at the DUT on the following edge.
            // rd_first+8 is READ+12: final input-register value is
            // consumed on this edge, two clocks after last SDRAM launch.
            dq_sample<=16'hxxxx;
            if(tick>=rd_first && tick<rd_first+8) begin
                ck(!dq_oe && addr[12:11]==0,"read data lane mask and DQ ownership");
                dq_sample<=memory_value(read_base+26'(tick-rd_first));
            end
            if(busy) begin
                busy_age=busy_age+1;
                if(busy_age>max_busy) max_busy=busy_age;
                ck(busy_age<=96,"bounded worker <=96 cycles");
            end else begin
                busy_age=0; ck(cmd==NOP&&!dq_oe,"no physical command without worker ownership");
                ck(!opened,"released worker with rows closed");
            end
            if(cmd!=NOP) ck(busy,"commands owned by worker");
            if(dq_oe) ck(cmd==WRITE,"only write cycle drives data");
            case(cmd)
                ACT: begin
                    ck(!opened && tick-pre_tick>=2,"ACT closed bank and tRP");
                    opened=1; active_chip=chip; active_bank=bank; active_row=addr;
                    act_tick=tick; acts=acts+1;
                end
                READ: begin
                    ck(opened && chip==active_chip && bank==active_bank && tick-act_tick>=2,"READ tRCD and exact opened row");
                    ck(addr[12:10]==0 && addr[2:0]==0,"READ aligned BL8 no AP and DQM=00");
                    ck(tick>=rd_first+8,"no overlapping read burst");
                    read_base={chip,bank,active_row,addr[9:0]};
                    ck(read_base==expected_burst,"exact linear physical read burst base");
                    expected_burst=expected_burst+26'd8;
                    rd_first=tick+4; reads=reads+1;
                end
                WRITE: begin
                    ck(opened && chip==active_chip && bank==active_bank && tick-act_tick>=2,"WRITE tRCD and correct opened row");
                    ck(addr[12:10]==0 && dq_oe,"WRITE single data DQM=00");
                    ck(tick>=rd_first+8,"no write during prior read");
                    ck(n_write<128,"fixture write capacity");
                    ck({chip,bank,active_row,addr[9:0]}==expected_write_addr&&dq_out==expected_write_data,"exact physical write address and data");
                    written_addr[n_write]={chip,bank,active_row,addr[9:0]};
                    written_data[n_write]=dq_out; n_write=n_write+1; writes=writes+1; write_tick=tick;
                end
                PRE: begin
                    ck(opened&&chip==active_chip&&bank==active_bank&&addr[10]==0,"PRE exactly owned bank");
                    ck(tick-act_tick>=3&&tick-write_tick>=1&&tick>=rd_first+8,"PRE tRAS/tWR and post-read capture");
                    opened=0; pre_tick=tick; pres=pres+1;
                end
                NOP: ;
                default: ck(0,"invalid worker command");
            endcase
        end
    end
    task request(input [25:0] a,input integer count,input logic wr,input [15:0] data,input logic bad,input integer hold_cycles);
        integer k,cmd_before;
        reg [15:0] held;
        reg held_last,held_error;
        begin
            @(negedge clk); cmd_before=acts;
            expected_burst={a[25:3],3'b000}; expected_write_addr=a; expected_write_data=data;
            req_addr=a; req_len=6'(count); req_write=wr; req_wdata=data; req_valid=1;
            while(!req_ready) @(negedge clk);
            @(posedge clk); @(negedge clk); req_valid=0;
            // Modify requester payload immediately; owned command must be latched.
            req_addr=26'h3ffffff; req_len=0; req_write=~wr; req_wdata=~data;
            wait(rsp_valid); @(negedge clk);
            ck(!busy,"physical worker idle before response publication");
            if(bad) ck(acts==cmd_before,"invalid request performs no ACT");
            for(k=0;k<(bad||wr?1:count);k=k+1) begin
                while(!rsp_valid) @(negedge clk);
                held=rsp_data; held_last=rsp_last; held_error=rsp_error;
                ck(held_error==bad&&held_last==(bad||wr||k==count-1),"framed response");
                ck(held==(bad||wr?16'h0000:memory_value(a+26'(k))),"exact returned data");
                repeat(hold_cycles) begin
                    @(negedge clk); ck(rsp_valid&&rsp_data===held&&rsp_last==held_last&&rsp_error==held_error&&!busy&&!req_ready,"backpressure holds only result");
                end
                rsp_ready=1; @(posedge clk); @(negedge clk); rsp_ready=0;
            end
            ck(!rsp_valid,"no extra response");
        end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0;
        // Physical grant unavailable — command remains unaccepted.
        @(negedge clk); grant=0; req_valid=1; req_addr=100; req_len=1;
        repeat(20) begin @(negedge clk); ck(!req_ready&&!busy&&!rsp_valid,"no grant no command"); end
        req_valid=0; grant=1;
        // Every read length and all BL8 offsets, deliberately varied hold.
        for(i=1;i<=32;i=i+1) for(j=0;j<8;j=j+1)
            request(26'h0015c00+26'(j),i,0,0,0,(i+j)%3);
        request(26'h00003fd,32,0,0,0,3); // cross row
        request(26'h07ffffd,32,0,0,0,1); // cross bank
        request(26'h1fffffd,32,0,0,0,2); // cross chip
        request(26'h3ffffe0,32,0,0,0,1); // last valid words
        request(26'h1fffffe,1,1,16'h1234,0,4);
        request(26'h2000000,1,1,16'habcd,0,4);
        request(26'h3ffffff,1,1,16'h9876,0,0);
        request(26'h1fffffa,12,0,0,0,8);
        request(26'h3fffff8,8,0,0,0,2);
        request(0,0,0,0,1,2);
        request(0,33,0,0,1,2);
        request(26'h3ffffff,2,0,0,1,2);
        request(0,2,1,16'h1,1,2);
        ck(acts==pres&&reads>250&&writes==3&&max_busy<=80,"all transactions closed within original 80-cycle budget");
        // Shared reset while read worker owns a row: externally benign
        // immediately, no stale response when a fresh request is accepted.
        @(negedge clk); req_addr=26'h10200; req_len=16; req_write=0; req_valid=1; expected_burst=26'h10200;
        wait(req_ready); @(posedge clk); @(negedge clk); req_valid=0;
        wait(busy&&cmd==READ); @(negedge clk); rst=1;
        repeat(3) @(negedge clk); rst=0;
        ck(!busy&&!rsp_valid,"reset cancels in-flight worker");
        request(26'h10200,16,0,0,0,4);
        $display("PASS XSD transfer %0d checks ACT=%0d READ=%0d WRITE=%0d PRE=%0d max_busy=%0d",checks,acts,reads,writes,pres,max_busy);
        $finish;
    end
    initial begin #3000000; $fatal(1,"transfer timeout"); end
endmodule

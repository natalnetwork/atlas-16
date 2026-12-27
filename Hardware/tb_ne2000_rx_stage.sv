`timescale 1ns/1ps
module tb_ne2000_rx_stage;
    logic clk=0,rst=0,abort_frame=0;
    logic start_valid=0;
    wire start_ready;
    logic [15:0] start_len;
    logic [47:0] station_mac;
    logic allow_broadcast,monitor;
    logic byte_valid=0,byte_last=0;
    logic [7:0] byte_data;
    wire byte_ready,result_valid;
    logic result_ready=0;
    wire [1:0] result;
    wire [15:0] frame_len;
    wire [7:0] receive_status;
    wire [31:0] fcs;
    logic read_req=0;
    logic [15:0] read_index;
    wire read_ready,read_valid,read_error;
    wire [7:0] read_byte;
    atlas_ne2000_rx_stage dut(.*);
    integer checks=0,f,rows,i,j,n,l,ab,mon,r,st,send_len,flags,v;
    logic [47:0] mac;
    logic [31:0] crc;
    logic [7:0] data[0:1513];
    string vectors;
    task tick; begin #5;clk=1;#1;clk=0;#4;end endtask
    task check(input logic condition,input string msg);
        begin checks=checks+1;if(condition!==1'b1)$fatal(1,"row %0d byte %0d %s",i,j,msg);end
    endtask
    task start_frame;
        begin
            start_valid=1;start_len=l;station_mac=mac;allow_broadcast=ab;monitor=mon;
            #1;check(start_ready && !byte_ready && !result_valid && !read_ready,"start readiness");
            tick;start_valid=0;
            // Descriptor configuration must be sampled at start, not while streaming.
            station_mac=~mac;allow_broadcast=!ab;monitor=!mon;
        end
    endtask
    initial begin
        rst=1;tick;rst=0;#1;
        check(start_ready && !result_valid && !read_valid,"reset");
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        f=$fopen(vectors,"r");
        for(i=0;i<rows;i=i+1)begin
            n=$fscanf(f,"%h %h %h %h %h %h %h %h %h\n",l,mac,ab,mon,r,st,crc,send_len,flags);
            if(n!=9)$fatal(1,"bad header");
            for(j=0;j<send_len;j=j+1)begin
                if($fscanf(f,"%h",v)!=1)$fatal(1,"bad payload");
                data[j]=v;
            end
            start_frame;
            for(j=0;j<send_len;j=j+1)begin
                if(j%13==7)begin
                    byte_valid=0;byte_last=1;byte_data=8'hde;tick;
                    check(byte_ready && !result_valid && !read_ready,"stall must not consume");
                end
                byte_valid=1;byte_data=data[j];byte_last=(j==send_len-1)&&!(flags&1);
                #1;check(byte_ready && !result_valid && !start_ready && !read_ready,"stream readiness");
                tick;
            end
            byte_valid=0;byte_last=0;#1;
            check(result_valid && !byte_ready && !start_ready,"result state");
            check(result===r[1:0] && receive_status===st[7:0] && fcs===crc &&
                  frame_len===(r==2?l[15:0]:16'd0),"result metadata/CRC");
            repeat(3)begin
                start_valid=1;byte_valid=1;tick;
                check(result_valid && !start_ready && !byte_ready && result===r[1:0] &&
                      receive_status===st[7:0] && fcs===crc,"result held under backpressure");
            end
            start_valid=0;byte_valid=0;
            if(r==2)begin
                for(j=0;j<l;j=j+1)begin
                    read_req=1;read_index=j;#1;check(read_ready,"read ready");
                    tick;check(read_valid && !read_error && read_byte===data[j],"synchronous staging byte");
                end
                read_index=l;tick;check(read_valid && read_error && read_byte==0,"reject end index");
                read_index=16'h0800;tick;check(read_valid && read_error && read_byte==0,"reject low index alias");
                read_index=16'hffff;tick;check(read_valid && read_error && read_byte==0,"reject alias");
                read_req=0;tick;check(!read_valid,"read pulse");
            end else begin
                read_req=1;read_index=0;tick;check(!read_ready && !read_valid,"rejected packet invisible");
                read_req=0;
            end
            result_ready=1;read_req=1;#1;check(!read_ready,"release wins read");
            tick;result_ready=0;read_req=0;
            check(!result_valid && start_ready && !read_valid,"released");
        end
        // Explicit transport cancellation terminates a truncated stream.
        l=60;mac=48'h020102030405;ab=1;mon=0;start_frame;
        byte_valid=1;byte_data=8'h02;tick;abort_frame=1;#1;
        check(!byte_ready,"abort wins byte");
        tick;abort_frame=0;byte_valid=0;
        check(result_valid && result==0 && frame_len==0 && fcs==0 && !read_ready,"abort result");
        result_ready=1;tick;result_ready=0;
        // Reset mid-stream, and reset while an accepted result/read is pending.
        l=60;mac=48'h020102030405;ab=1;mon=0;start_frame;
        byte_valid=1;byte_data=8'h02;tick;rst=1;tick;rst=0;byte_valid=0;
        #1;check(start_ready && !result_valid && !read_ready && !read_valid,"midstream reset");
        start_frame;
        for(j=0;j<60;j=j+1)begin
            byte_valid=1;byte_data=j<6?8'hff:8'h00;byte_last=j==59;tick;
        end
        byte_valid=0;byte_last=0;check(result_valid && result==2,"reset fixture accepted");
        read_req=1;read_index=0;tick;check(read_valid && read_byte==8'hff,"reset fixture read");
        rst=1;tick;rst=0;read_req=0;#1;
        check(start_ready && !result_valid && !read_ready && !read_valid,"result reset hides old bytes");
        $display("PASS RX staging %0d frames, %0d checks",rows,checks);$finish;
    end
endmodule

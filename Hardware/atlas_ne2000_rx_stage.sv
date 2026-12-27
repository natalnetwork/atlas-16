// MIT — bounded offline L2 receive staging, one clock domain.
// Producer supplies FCS-free Ethernet bytes, one complete frame at a time.
// station_mac[47:40] is the first octet. CRC32 output is the host numeric
// value; the future writer appends least significant byte first.
// No NIC SRAM writes, ring publication, IRQ, or host interface here.
module atlas_ne2000_rx_stage(
    input logic clk,rst,abort_frame,
    input logic start_valid,
    output logic start_ready,
    input logic [15:0] start_len,
    input logic [47:0] station_mac,
    input logic allow_broadcast,monitor,
    input logic byte_valid,byte_last,
    input logic [7:0] byte_data,
    output logic byte_ready,
    output logic result_valid,
    input logic result_ready,
    // 0 malformed/aborted, 1 filtered, 2 accepted. Metadata zero on reject.
    output logic [1:0] result,
    output logic [15:0] frame_len,
    output logic [7:0] receive_status,
    output logic [31:0] fcs,
    // Accepted-result-only synchronous indexed read pulse; release wins.
    input logic read_req,
    input logic [15:0] read_index,
    output logic read_ready,read_valid,read_error,
    output logic [7:0] read_byte
);
    localparam IDLE=2'd0, RECEIVE=2'd1, RESULT=2'd2;
    logic [1:0] state;
    logic [10:0] length,index;
    logic [47:0] mac_shift;
    logic ab,mon,match_mac,all_ff,group_address;
    logic [31:0] crc;
    logic [7:0] payload [0:1513];
    logic [7:0] ram_byte;
    function automatic [31:0] crc_octet(input [31:0] previous,input [7:0] octet);
        reg [31:0] c;
        integer bit_no;
        begin
            c=previous ^ {24'b0,octet};
            for(bit_no=0;bit_no<8;bit_no=bit_no+1)
                c=(c>>1) ^ (c[0]?32'hedb88320:32'b0);
            crc_octet=c;
        end
    endfunction
    wire [31:0] crc_next=crc_octet(crc,byte_data);
    wire byte_fire=byte_ready&&byte_valid;
    wire read_fire=read_ready&&read_req;
    wire read_in_range=read_index<frame_len; // frame_len always <=1514 here.
    assign start_ready=!rst&&state==IDLE;
    assign byte_ready=!rst&&!abort_frame&&state==RECEIVE;
    assign result_valid=!rst&&state==RESULT;
    assign read_ready=result_valid&&result==2&&!result_ready;
    assign read_byte=read_valid&&!read_error?ram_byte:8'b0;
    // Explicit single synchronous write/read port shape, no reset on RAM.
    always_ff @(posedge clk) begin
        if(byte_fire) payload[index]<=byte_data;
        if(read_fire&&read_in_range) ram_byte<=payload[read_index[10:0]];
    end
    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE;length<=0;index<=0;mac_shift<=0;
            ab<=0;mon<=0;match_mac<=0;all_ff<=0;group_address<=0;
            crc<=32'hffffffff;result<=0;frame_len<=0;receive_status<=0;fcs<=0;
            read_valid<=0;read_error<=0;
        end else begin
            read_valid<=read_fire;
            read_error<=read_fire&&!read_in_range;
            case(state)
                IDLE: if(start_valid&&start_ready) begin
                    result<=0;frame_len<=0;receive_status<=0;fcs<=0;
                    index<=0;crc<=32'hffffffff;
                    if(start_len<16'd60||start_len>16'd1514) state<=RESULT;
                    else begin
                        state<=RECEIVE;length<=start_len[10:0];
                        mac_shift<=station_mac;ab<=allow_broadcast;mon<=monitor;
                        match_mac<=1;all_ff<=1;group_address<=0;
                    end
                end
                RECEIVE: if(abort_frame) state<=RESULT;
                else if(byte_fire) begin
                    crc<=crc_next;
                    if(index<6) begin
                        match_mac<=match_mac&&(byte_data==mac_shift[47:40]);
                        all_ff<=all_ff&&(byte_data==8'hff);
                        mac_shift<={mac_shift[39:0],8'b0};
                        if(index==0)group_address<=byte_data[0];
                    end
                    // A frame must assert LAST on exactly its declared final byte.
                    if(byte_last!=(index==length-11'd1)) state<=RESULT;
                    else if(byte_last) begin
                        state<=RESULT;
                        if(!mon&&((all_ff&&ab)||(!all_ff&&!group_address&&match_mac))) begin
                            result<=2;frame_len<={5'b0,length};
                            receive_status<=all_ff?8'h21:8'h01;fcs<=~crc_next;
                        end else result<=1;
                    end else index<=index+11'd1;
                end
                RESULT: if(result_ready) state<=IDLE;
                default: state<=IDLE;
            endcase
        end
    end
endmodule

// MIT — pure RX ring admission / layout helper, no SRAM writes.
// Frame length excludes FCS. Header count includes FCS, excludes header.
// Result: 0 invalid geometry, 1 invalid length, 2 overflow, 3 accepted.
// All descriptor fields zero on rejection. No receive filter or IRQ here.
module atlas_ne2000_rx_plan(
    input logic [7:0] pstart,pstop,bnry,curr,
    input logic [15:0] frame_len,
    output logic [1:0] result,
    output logic [7:0] next_page,
    output logic [15:0] count,start_addr,first_len,second_len
);
    wire ring_ok=pstart>8'h40&&pstart<pstop&&pstop<=8'h80&&
                 bnry>=pstart&&bnry<pstop&&curr>=pstart&&curr<pstop;
    wire length_ok=frame_len>=16'd60&&frame_len<=16'd1514;
    wire [8:0] span={1'b0,pstop}-{1'b0,pstart};
    wire [8:0] free_pages=bnry>=curr?
        {1'b0,bnry}-{1'b0,curr}:
        span+{1'b0,bnry}-{1'b0,curr};
    wire [16:0] packet_bytes={1'b0,frame_len}+17'd8;
    wire [16:0] rounded_bytes=packet_bytes+17'd255;
    wire [8:0] pages=rounded_bytes[16:8];
    wire [8:0] after_page={1'b0,curr}+pages;
    wire [8:0] wrapped_page=after_page-span;
    wire [15:0] to_end={pstop-curr,8'b0};
    always_comb begin
        result=0;next_page=0;count=0;start_addr=0;first_len=0;second_len=0;
        if(ring_ok) begin
            if(!length_ok)result=1;
            // Keep BNRY and the possible next-header page guest-owned.
            else if(pages>=free_pages)result=2;
            else begin
                result=3;
                next_page=after_page>={1'b0,pstop}?wrapped_page[7:0]:after_page[7:0];
                count=frame_len+16'd4;
                start_addr={curr,8'b0};
                first_len=packet_bytes[15:0]<to_end?packet_bytes[15:0]:to_end;
                second_len=packet_bytes[15:0]-first_len;
            end
        end
    end
endmodule

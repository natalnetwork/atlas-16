// One owned dual-clock scanline slot; instantiate independently for ping-pong
// or a deeper pool. Producer fills exactly 32 (1bpp) or 256 (8bpp) contiguous
// words; only a completed line may cross to the pixel domain. Consumer must
// release every offered line, including stale/unneeded lines. Scheduler must
// drain stale ownership before frame-ID reuse; tags alone do not prove age.
// Shared board reset assertion, domain-local release. No RAM array reset:
// ownership/validity invalidates old contents. Physical dual-clock BRAM
// inference, bundled descriptor timing and synchronizer placement unverified.
module atlas_vga_line_slot #(parameter integer WIDE_720=0, ROW_BITS=8+WIDE_720, INDEX_BITS=8+WIDE_720) (
    input logic sys_clk,sys_rst,
    input logic start,
    output logic start_ready,
    input logic [25:0] line_base,
    input logic [15:0] line_frame,
    input logic [ROW_BITS-1:0] line_y,
    input logic line_color,
    output logic fill_error,
    input logic put_valid,
    output logic put_ready,
    input logic [15:0] put_data,
    input logic abort_fill,

    input logic pixel_clk,pixel_rst,
    output logic available,
    output logic [25:0] pixel_base,
    output logic [15:0] pixel_frame,
    output logic [ROW_BITS-1:0] pixel_line,
    output logic pixel_color,
    input logic read_enable,
    input logic [INDEX_BITS-1:0] read_index,
    output logic read_valid,
    output logic [25:0] read_tag,
    output logic [15:0] read_frame,read_data,
    input logic release_slot
);
    logic [15:0] words [0:(WIDE_720?359:255)];
    logic filling,req,ack,pixel_owned;
    logic [INDEX_BITS-1:0] write_index;
    logic [25:0] held_base;
    logic [15:0] held_frame;
    logic [ROW_BITS-1:0] held_line;
    logic held_color;
    logic [26:0] last_addr;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync;
    logic write_word,read_word;
    logic [15:0] ram_read;
    logic rd_valid;
    logic [25:0] rd_tag;
    logic [15:0] rd_frame;

    assign last_addr={1'b0,line_base}+(line_color?(WIDE_720?27'd359:27'd255):27'd31);
    assign start_ready=!sys_rst && !filling && req==ack_sync[1];
    assign put_ready=!sys_rst && filling && !abort_fill;
    assign write_word=put_valid && put_ready;
    // Registered dual-clock RAM read. No read while producer can own slot.
    assign available=!pixel_rst && pixel_owned;
    assign read_word=available && !release_slot && read_enable &&
                     (pixel_color ? (!WIDE_720 || read_index<360) : read_index<32);
    assign read_valid=!pixel_rst && rd_valid;
    assign read_tag=read_valid?rd_tag:26'b0;
    assign read_frame=read_valid?rd_frame:16'b0;
    assign read_data=read_valid?ram_read:16'b0;

    always_ff @(posedge sys_clk)
        if(write_word) words[write_index]<=put_data;
    always_ff @(posedge pixel_clk)
        if(read_word) ram_read<=words[read_index];

    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin
            req<=0; ack_sync<=0; filling<=0; write_index<=0;
            held_base<=0; held_frame<=0; held_line<=0; held_color<=0;
            fill_error<=0;
        end else begin
            ack_sync<={ack_sync[0],ack};
            if(start && start_ready) begin
                if(last_addr[26]) fill_error<=1;
                else begin
                    held_base<=line_base; held_frame<=line_frame;
                    held_line<=line_y; held_color<=line_color;
                    filling<=1; write_index<=0; fill_error<=0;
                end
            end else if(filling) begin
                if(abort_fill) begin filling<=0; write_index<=0; end
                else if(write_word) begin
                    if(write_index==(held_color?(WIDE_720?INDEX_BITS'(359):INDEX_BITS'(255)):INDEX_BITS'(31))) begin
                        filling<=0; req<=~req; // all words committed on this edge
                    end else write_index<=write_index+1'b1;
                end
            end
        end
    end

    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) begin
            req_sync<=0; ack<=0; pixel_owned<=0;
            pixel_base<=0; pixel_frame<=0; pixel_line<=0; pixel_color<=0;
            rd_valid<=0; rd_tag<=0; rd_frame<=0;
        end else begin
            req_sync<={req_sync[0],req};
            rd_valid<=read_word;
            if(read_word) begin
                rd_tag<=pixel_base+26'(read_index); rd_frame<=pixel_frame;
            end
            // Descriptor and all preceding RAM stores remain stable until
            // a release crosses back. No new slot may overwrite while owned.
            if(!pixel_owned && req_sync[1]!=ack) begin
                pixel_base<=held_base; pixel_frame<=held_frame;
                pixel_line<=held_line; pixel_color<=held_color;
                pixel_owned<=1;
            end else if(pixel_owned && release_slot) begin
                pixel_owned<=0; ack<=req_sync[1];
            end
        end
    end
endmodule

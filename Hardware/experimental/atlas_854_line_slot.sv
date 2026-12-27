// Fixed 427-word dual-clock RGB332 source row. Derived from the original
// Atlas line-slot ownership handshake, with no reset of RAM contents.
// Shared reset assertion required for both domains. The descriptor and RAM
// stay stable from producer publish toggle until pixel-side release ack.
// No physical bundled-data/CDC proof until separate Quartus STA review.
module atlas_854_line_slot(
    input logic sys_clk,sys_rst,start,
    output logic start_ready,
    input logic [25:0] line_base,
    input logic [15:0] line_frame,
    input logic [8:0] line_y,
    output logic fill_error,
    input logic put_valid,
    output logic put_ready,
    input logic [15:0] put_data,
    input logic abort_fill,
    input logic pixel_clk,pixel_rst,
    output logic available,
    output logic [25:0] pixel_base,
    output logic [15:0] pixel_frame,
    output logic [8:0] pixel_line,
    input logic read_enable,
    input logic [8:0] read_index,
    output logic read_valid,
    output logic [25:0] read_tag,
    output logic [15:0] read_frame,read_data,
    input logic release_slot
);
    logic [15:0] words[0:426];
    logic filling,req,ack,pixel_owned;
    logic [8:0] write_index,held_line;
    logic [25:0] held_base;
    logic [15:0] held_frame;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync;
    logic [15:0] ram_read;
    logic rd_valid;
    logic [25:0] rd_tag;
    logic [15:0] rd_frame;
    wire [26:0] last_addr={1'b0,line_base}+27'd426;
    assign start_ready=!sys_rst&&!filling&&req==ack_sync[1];
    assign put_ready=!sys_rst&&filling&&!abort_fill;
    wire write_word=put_valid&&put_ready;
    assign available=!pixel_rst&&pixel_owned;
    wire read_word=available&&!release_slot&&read_enable&&read_index<9'd427;
    assign read_valid=!pixel_rst&&rd_valid;
    assign read_tag=read_valid?rd_tag:26'd0;
    assign read_frame=read_valid?rd_frame:16'd0;
    assign read_data=read_valid?ram_read:16'd0;
    always_ff @(posedge sys_clk)if(write_word)words[write_index]<=put_data;
    always_ff @(posedge pixel_clk)if(read_word)ram_read<=words[read_index];
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            req<=0;ack_sync<=0;filling<=0;write_index<=0;held_base<=0;held_frame<=0;held_line<=0;fill_error<=0;
        end else begin
            ack_sync<={ack_sync[0],ack};
            if(start&&start_ready)begin
                if(last_addr[26]||line_y>=9'd480)fill_error<=1;
                else begin
                    held_base<=line_base;held_frame<=line_frame;held_line<=line_y;
                    filling<=1;write_index<=0;fill_error<=0;
                end
            end else if(filling)begin
                if(abort_fill)begin filling<=0;write_index<=0;end
                else if(write_word)begin
                    if(write_index==9'd426)begin filling<=0;req<=~req;end
                    else write_index<=write_index+1'b1;
                end
            end
        end
    end
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            req_sync<=0;ack<=0;pixel_owned<=0;pixel_base<=0;pixel_frame<=0;pixel_line<=0;
            rd_valid<=0;rd_tag<=0;rd_frame<=0;
        end else begin
            req_sync<={req_sync[0],req};
            rd_valid<=read_word;
            if(read_word)begin rd_tag<=pixel_base+26'(read_index);rd_frame<=pixel_frame;end
            if(!pixel_owned&&req_sync[1]!=ack)begin
                pixel_base<=held_base;pixel_frame<=held_frame;pixel_line<=held_line;pixel_owned<=1;
            end else if(pixel_owned&&release_slot)begin pixel_owned<=0;ack<=req_sync[1];end
        end
    end
endmodule

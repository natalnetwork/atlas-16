// Three independent logical source rows for 854x480 -> 720p60 scaling.
// A selected source row remains locked through horizontal blanking AND
// both output rows that can repeat it. Only a source-release indication
// (or old epoch/reset) ends ownership; physical line boundaries do not.
// All addresses and descriptors are verified in the receiving domain.
module atlas_854_line_pool(
    input logic sys_clk,sys_rst,
    input logic [2:0] start,
    output logic [2:0] start_ready,
    input logic [77:0] line_base,
    input logic [47:0] line_frame,
    input logic [26:0] line_y,
    output logic [2:0] fill_error,
    input logic [2:0] put_valid,
    output logic [2:0] put_ready,
    input logic [47:0] put_data,
    input logic [2:0] abort_fill,
    input logic pixel_clk,pixel_rst,
    input logic [15:0] frame_id,
    input logic frame_start,
    input logic [25:0] active_base,
    input logic config_error,
    input logic [8:0] source_y,source_floor,
    input logic source_release,
    input logic look_needed,
    input logic [8:0] look_y,look_index,
    output logic [2:0] available,
    output logic word_valid,
    output logic [25:0] word_tag,
    output logic [15:0] word_frame,word_data
);
    wire [77:0] pixel_base,rd_tag;
    wire [47:0] pixel_frame,rd_frame,rd_data;
    wire [26:0] pixel_y;
    wire [2:0] rd_valid,good_descriptor,match_line,release_slot,chosen,read_enable;
    // CDC descriptor capture is followed by a pixel-local arithmetic
    // register. Keep the externally visible ownership handshake unchanged,
    // but do not select or release an offered row before this stage is valid.
    logic [2:0] offset_ready;
    logic [2:0] row_lock;
    always_ff @(posedge pixel_clk)
        if(pixel_rst) offset_ready<=0;
        else offset_ready<=available;
    logic [8:0] lock_y;
    // Lock protects a complete logical row including any repeated line
    // and all blanking clocks. A late duplicate cannot preempt it.
    assign chosen=(|row_lock&&lock_y==look_y)?(row_lock&match_line):
        match_line[0]?3'b001:match_line[1]?3'b010:match_line[2]?3'b100:3'b000;
    assign read_enable=!pixel_rst&&look_needed?chosen:3'b000;
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst||frame_start)begin row_lock<=0;lock_y<=0;end
        else if((|row_lock)&&((source_release&&lock_y==source_y)||(lock_y<source_floor)))begin row_lock<=0;end
        else if(|read_enable)begin row_lock<=chosen;lock_y<=look_y;end
    end
    genvar i;
    generate for(i=0;i<3;i=i+1)begin: slots
        wire [8:0] y=pixel_y[9*i+:9];
        wire [17:0] yw=18'(y);
        // 427=256+128+32+8+2+1, 479*427 fits 18 bits.
        logic [17:0] offset;
        always_ff @(posedge pixel_clk)
            if(pixel_rst) offset<=0;
            else offset<=(yw<<8)+(yw<<7)+(yw<<5)+(yw<<3)+(yw<<1)+yw;
        wire [26:0] expected_base={1'b0,active_base}+27'(offset);
        assign good_descriptor[i]=available[i]&&offset_ready[i]&&!config_error&&
            pixel_frame[16*i+:16]==frame_id&&y<9'd480&&!expected_base[26]&&pixel_base[26*i+:26]==expected_base[25:0];
        assign match_line[i]=good_descriptor[i]&&look_needed&&y==look_y;
        assign release_slot[i]=available[i]&&offset_ready[i]&&(frame_start||!good_descriptor[i]||
            y<source_floor||(source_release&&y==source_y)||((|row_lock)&&lock_y==y&&!row_lock[i]));
        atlas_854_line_slot slot(
            .sys_clk(sys_clk),.sys_rst(sys_rst),.start(start[i]),.start_ready(start_ready[i]),
            .line_base(line_base[26*i+:26]),.line_frame(line_frame[16*i+:16]),.line_y(line_y[9*i+:9]),
            .fill_error(fill_error[i]),.put_valid(put_valid[i]),.put_ready(put_ready[i]),.put_data(put_data[16*i+:16]),.abort_fill(abort_fill[i]),
            .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.available(available[i]),.pixel_base(pixel_base[26*i+:26]),
            .pixel_frame(pixel_frame[16*i+:16]),.pixel_line(pixel_y[9*i+:9]),.read_enable(read_enable[i]),.read_index(look_index),
            .read_valid(rd_valid[i]),.read_tag(rd_tag[26*i+:26]),.read_frame(rd_frame[16*i+:16]),.read_data(rd_data[16*i+:16]),
            .release_slot(release_slot[i]));
    end endgenerate
    // Fail closed on zero or multiple returning rows.
    always_comb begin
        word_valid=1;word_tag=0;word_frame=0;word_data=0;
        case(rd_valid)
            3'b001:begin word_tag=rd_tag[25:0];word_frame=rd_frame[15:0];word_data=rd_data[15:0];end
            3'b010:begin word_tag=rd_tag[51:26];word_frame=rd_frame[31:16];word_data=rd_data[31:16];end
            3'b100:begin word_tag=rd_tag[77:52];word_frame=rd_frame[47:32];word_data=rd_data[47:32];end
            default:word_valid=0;
        endcase
    end
endmodule

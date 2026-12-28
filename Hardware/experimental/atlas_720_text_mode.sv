// Native 106x34 fixed-cell text plane, direct 1280x720, 12x21 cells.
// Font MSB-left, one character/attribute word per cell. Two complete
// frame banks with explicit ownership: no pixel/system RAM collisions.
// Both domains share board reset assertion; release may be independently
// synchronized. Physical CDC, M10K and timing still require Quartus.
module atlas_720_text_mode #(parameter FONT_FILE="atlas_native12x21.hex", parameter USE_LITERAL_FONT=0)(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic stage_start,stage_put,stage_commit,stage_abort,
    input logic [15:0] stage_data,
    output logic stage_ready,put_ready,pending,reject,
    output logic [11:0] stage_count,
    output logic front_valid,front_bank,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic hs,vs,de,
    output logic [7:0] r,g,b
);
    localparam integer CELLS=3604;
    logic filling,fill_bank,req_bank;
    (* async_reg = "true" *) logic [1:0] ack_sync,req_sync;
    // Publication bit is the bank number; after ack, that bank is the
    // front. The next writer exclusively owns the other bank.
    assign pending=req_bank!=ack_sync[1];
    assign stage_ready=!sys_rst&&!pending&&!filling;
    assign put_ready=!sys_rst&&!pending&&filling&&stage_count<12'd3604;
    wire conflict=(stage_start&&(stage_put||stage_commit||stage_abort))||
        (stage_put&&(stage_commit||stage_abort))||(stage_commit&&stage_abort);
    wire accept_put=stage_put&&!conflict&&put_ready;
    (* ramstyle = "M10K" *) logic [15:0] text0[0:CELLS-1],text1[0:CELLS-1];
    // Reset the ownership/validity metadata, never the RAM array.
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            ack_sync<=0;req_bank<=0;filling<=0;fill_bank<=1;stage_count<=0;reject<=0;
        end else begin
            ack_sync<={ack_sync[0],front_bank};
            if(conflict)reject<=1;
            else if(stage_start)begin
                if(stage_ready)begin filling<=1;fill_bank<=~req_bank;stage_count<=0;reject<=0;end
                else reject<=1;
            end else if(stage_put)begin
                if(put_ready)stage_count<=stage_count+1'b1;
                else reject<=1;
            end else if(stage_abort)begin
                if(filling&&!pending)begin filling<=0;stage_count<=0;end
                else reject<=1;
            end else if(stage_commit)begin
                if(filling&&!pending&&stage_count==12'd3604)begin
                    req_bank<=fill_bank;filling<=0;stage_count<=0;
                end else reject<=1;
            end
        end
    end
    always_ff @(posedge sys_clk)begin
        if(accept_put&&!fill_bank)text0[stage_count]<=stage_data;
        if(accept_put&&fill_bank)text1[stage_count]<=stage_data;
    end

    // Direct native coordinates, no rational scaling. Keep the
    // original 3604-word publication protocol and named CDC stages.
    wire frame_start,mapper_hs,mapper_vs,mapper_de,grid;
    wire [3:0] glyph_x;
    wire [4:0] glyph_y;
    wire [11:0] cell_addr;
    atlas_720_cell_coords raster(.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .hcount(hcount),.vcount(vcount),.frame_start(frame_start),.in_grid(grid),
        .glyph_x(glyph_x),.glyph_y(glyph_y),.cell_addr(cell_addr),
        .hsync(mapper_hs),.vsync(mapper_vs),.de(mapper_de));

    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin req_sync<=0;front_bank<=0;front_valid<=0;end
        else begin
            req_sync<={req_sync[0],req_bank};
            // Old frame and its last two pipeline stages are already in
            // vertical blank. Acknowledgment returns old bank ownership.
            if(frame_start&&req_sync[1]!=front_bank)begin front_bank<=req_sync[1];front_valid<=1;end
        end
    end

    wire active=hcount<11'd1280&&vcount<10'd720;
    wire in_grid=grid&&front_valid;
    logic [15:0] text_q0,text_q1;
    logic valid0,bank0,valid1,visible0,visible1;
    logic [4:0] gy0;
    logic [3:0] x0,x1;
    logic [7:0] attr1;
    logic [11:0] font_q;
    (* ramstyle = "M10K" *) logic [11:0] font_rom[0:8191];
    generate if(USE_LITERAL_FONT)begin:fit_font
        initial $readmemh("atlas_native12x21.hex",font_rom);
    end else begin:model_font
        initial $readmemh(FONT_FILE,font_rom);
    end endgenerate
    // Each array has a single synchronous pixel-port reader and a single
    // independent system-port writer. Ownership excludes concurrent access.
    always_ff @(posedge pixel_clk)begin
        if(in_grid&&!pixel_rst&&!front_bank)text_q0<=text0[cell_addr];
        if(in_grid&&!pixel_rst&& front_bank)text_q1<=text1[cell_addr];
    end
    wire [15:0] selected_cell=bank0?text_q1:text_q0;
    always_ff @(posedge pixel_clk)if(valid0&&!pixel_rst)
        font_q<=font_rom[{selected_cell[7:0],gy0}];
    logic hs1,vs1,de1;
    function automatic [7:0] palette(input logic [3:0] c);begin
        case(c)
          0:palette=8'h00;1:palette=8'h02;2:palette=8'h10;3:palette=8'h12;
          4:palette=8'h80;5:palette=8'h82;6:palette=8'h94;7:palette=8'hb6;
          8:palette=8'h49;9:palette=8'h03;10:palette=8'h1c;11:palette=8'h1f;
          12:palette=8'he0;13:palette=8'he3;14:palette=8'hfc;15:palette=8'hff;
          default:palette=8'd0;
        endcase
    end endfunction
    wire [7:0] colour=valid1?palette(font_q[4'd11-x1]?attr1[3:0]:attr1[7:4]):(visible1?8'h02:8'd0);
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            valid0<=0;visible0<=0;visible1<=0;bank0<=0;gy0<=0;x0<=0;x1<=0;valid1<=0;attr1<=0;
            hs1<=0;vs1<=0;de1<=0;hs<=0;vs<=0;de<=0;r<=0;g<=0;b<=0;
        end else begin
            valid0<=in_grid;visible0<=active&&front_valid;visible1<=visible0;bank0<=front_bank;gy0<=glyph_y;x0<=glyph_x;
            valid1<=valid0;x1<=x0;attr1<=selected_cell[15:8];
            hs1<=mapper_hs;vs1<=mapper_vs;de1<=mapper_de;
            hs<=hs1;vs<=vs1;de<=de1;
            r<={colour[7:5],colour[7:5],colour[7:6]};
            g<={colour[4:2],colour[4:2],colour[4:3]};
            b<={4{colour[1:0]}};
        end
    end
endmodule

// Isolated hardware diagnostic, not full AtlasOS/Hack+ board. Native
// synchronous Hack CPU executes a ROM using the real text terminal driver.
module atlas_text720_diag_core(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    output logic hs,vs,de,
    output logic [23:0] rgb,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic front_valid,
    output logic done,failed
);
    wire [14:0] pc;
    wire [15:0] instruction,addr,dataout,datain,mmio_rdata;
    wire mem_write,per_write,retire;
    wire selected=!sys_rst&&addr>=16'h6080&&addr<=16'h6083;
    hack_rom #(.USE_TEST_ROM(1)) program_rom(.clk(sys_clk),.pc(pc),.instruction(instruction),
        .wr_addr(15'd0),.wr_data(16'd0),.wr_en(1'b0));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(0),.IRQ_EXT(0)) cpu(.clk(sys_clk),.rst(sys_rst),.hold(1'b0),
        .instruction(instruction),.mem_in(datain),.mem_out(dataout),.mem_addr(addr),.mem_write(mem_write),
        .instruction_valid(),.mem_read_intent(),.mem_write_intent(),.retire(retire),.irq_mode(1'b0),
        .irq_valid(1'b0),.irq_vector(15'd0),.irq_accept(),.irq_return_request(),.irq_return_commit(),.irq_context_valid(),.pc(pc));
    hack_ram #(.SYNC_READ(1)) ram(.clk(sys_clk),.fb_rd_clk(pixel_clk),.rst(sys_rst),.hack_plus(1'b1),
        .address(addr),.data_in(dataout),.write_en(mem_write),.data_out(datain),.keyboard_in(16'd0),
        .fb_addr(),.fb_data(),.fb_write(),.fb_rd_addr(13'd0),.fb_rd_data(),
        .per_addr(),.per_data(),.per_write(per_write),.per_read(selected?mmio_rdata:16'd0));
    wire stage_start,stage_put,stage_commit,stage_abort;
    wire [15:0] stage_data;
    wire stage_ready,put_ready,pending,reject,front_bank;
    wire [11:0] stage_count;
    atlas_854_text_mmio regs(.clk(sys_clk),.rst(sys_rst),.cpu_select(selected),.cpu_write(per_write),
        .cpu_addr(addr[1:0]),.cpu_wdata(dataout),.cpu_rdata(mmio_rdata),
        .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),.stage_abort(stage_abort),
        .stage_data(stage_data),.stage_ready(stage_ready),.put_ready(put_ready),.pending(pending),
        .reject(reject),.stage_count(stage_count));
    atlas_854_text_mode #(.USE_LITERAL_FONT(1)) text_plane(.sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),.stage_abort(stage_abort),.stage_data(stage_data),
        .stage_ready(stage_ready),.put_ready(put_ready),.pending(pending),.reject(reject),.stage_count(stage_count),
        .front_valid(front_valid),.front_bank(front_bank),.hcount(hcount),.vcount(vcount),.source_x(),.source_y(),
        .hs(hs),.vs(vs),.de(de),.r(rgb[23:16]),.g(rgb[15:8]),.b(rgb[7:0]));
    // Observe real committed guest marker, independent of display data.
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin done<=0;failed<=0;end
        else begin
            if(reject)failed<=1;
            if(mem_write&&addr==16'd13618)begin
                if(dataout==16'd12345)done<=1;
                else if(dataout==16'h7fff)failed<=1;
            end
        end
    end
endmodule

// Standalone native AtlasOS 720p ROM cold-start test. No HPS, external
// DDR, GPIO, USB or storage connections. This is the actual Hack CPU,
// synchronous RAM/Screen, initialized BRAM instruction memory and native
// guest shell, in a minimal test vehicle rather than full Hack+ hardware.
module atlas_rom720_core(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic demo_press,demo_select, // synchronized one-cycle command request
    output logic boot_ready,shell_ready,boot_fail,demo_busy,demo_done,
    output logic hs,vs,de,
    output logic [23:0] rgb,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic front_valid
);
    wire [14:0] pc;
    wire [15:0] instruction,mem_in,mem_out,mem_addr;
    wire mem_write,retire,per_write;
    wire selected=!sys_rst&&mem_addr>=16'h6080&&mem_addr<=16'h6083;
    wire [15:0] mmio_rdata;

    logic [15:0] demo_key;
    logic [15:0] kernel_status,console_init,console_request,console_result,shell_state;
    logic [15:0] last_key,key_events,shell_seen,completed;
    // Use the literal synthesis filename already supported by hack_rom.
    // HPS write port is permanently disabled in this standalone image.
    hack_rom #(.USE_TEST_ROM(1)) rom_inst(.clk(sys_clk),.pc(pc),.instruction(instruction),
        .wr_addr(15'd0),.wr_data(16'd0),.wr_en(1'b0));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(0),.IRQ_EXT(0)) cpu_inst(
        .clk(sys_clk),.rst(sys_rst),.hold(1'b0),.instruction(instruction),.mem_in(mem_in),
        .mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.instruction_valid(),
        .mem_read_intent(),.mem_write_intent(),.retire(retire),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),
        .irq_accept(),.irq_return_request(),.irq_return_commit(),.irq_context_valid(),.pc(pc));
    hack_ram #(.SYNC_READ(1)) ram_inst(.clk(sys_clk),.fb_rd_clk(pixel_clk),.rst(sys_rst),
        .hack_plus(1'b1),.address(mem_addr),.data_in(mem_out),.write_en(mem_write),.data_out(mem_in),
        .keyboard_in(demo_key),.fb_addr(),.fb_data(),.fb_write(),.fb_rd_addr(13'd0),.fb_rd_data(),
        .per_addr(),.per_data(),.per_write(per_write),.per_read(selected?mmio_rdata:16'd0));

    // Observe real committed guest ABI writes; never manufacture a
    // shell response or write the guest memory from host/demo logic.
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            kernel_status<=0;console_init<=0;console_request<=0;console_result<=0;shell_state<=0;
            last_key<=0;key_events<=0;shell_seen<=0;completed<=0;
        end else if(mem_write)case(mem_addr)
            16'd16:kernel_status<=mem_out;
            16'd23:last_key<=mem_out;
            16'd24:key_events<=mem_out;
            16'd142:console_init<=mem_out;
            16'd146:console_request<=mem_out;
            16'd147:console_result<=mem_out;
            16'd155:shell_state<=mem_out;
            16'd156:shell_seen<=mem_out;
            16'd187:completed<=mem_out;
            default:;
        endcase
    end
    assign boot_ready=kernel_status==16'h1602&&!sys_rst;
    assign boot_fail=kernel_status==16'h16ff&&!sys_rst;
    assign shell_ready=boot_ready&&console_init==16'd2&&shell_state==16'd1&&console_request==0&&
        console_result!=16'd1&&key_events==shell_seen&&last_key==0;

    // A front-panel button is a demonstration input device, not a USB
    // keyboard. SW0 captured on request chooses HELP or VERSION. Each key
    // is held until the guest's keyboard service acknowledges it by
    // incrementing RAM24, then released and processed before the next.
    typedef enum logic [1:0] {IDLE,KEY_DOWN,KEY_RELEASE} demo_state_t;
    demo_state_t state;
    logic selection;
    logic [3:0] key_index;
    logic [15:0] sent_event,old_completed;
    wire [3:0] final_index=selection?4'd7:4'd4;
    function automatic [15:0] command_key(input bit sel,input [3:0] k);
        if(sel)case(k)
            0:command_key=16'd86; // V
            1:command_key=16'd69; // E
            2:command_key=16'd82; // R
            3:command_key=16'd83; // S
            4:command_key=16'd73; // I
            5:command_key=16'd79; // O
            6:command_key=16'd78; // N
            default:command_key=16'd128; // Enter (Hack keycode)
        endcase else case(k)
            0:command_key=16'd72; // H
            1:command_key=16'd69; // E
            2:command_key=16'd76; // L
            3:command_key=16'd80; // P
            default:command_key=16'd128;
        endcase
    endfunction
    assign demo_busy=!sys_rst&&state!=IDLE;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            state<=IDLE;demo_key<=0;demo_done<=0;selection<=0;key_index<=0;sent_event<=0;old_completed<=0;
        end else case(state)
            IDLE:if(demo_press&&shell_ready)begin
                selection<=demo_select;key_index<=0;sent_event<=key_events;old_completed<=completed;
                demo_key<=command_key(demo_select,0);demo_done<=0;state<=KEY_DOWN;
            end
            KEY_DOWN:if(key_events!=sent_event)begin demo_key<=0;state<=KEY_RELEASE;end
            KEY_RELEASE:if(shell_ready)begin
                if(key_index==final_index)begin
                    if(completed!=old_completed)begin demo_done<=1;state<=IDLE;end
                end else begin
                    key_index<=key_index+1'b1;sent_event<=key_events;
                    demo_key<=command_key(selection,key_index+1'b1);state<=KEY_DOWN;
                end
            end
            default:begin state<=IDLE;demo_key<=0;end
        endcase
    end


    // Real native text-plane registers. All other peripheral reads return
    // zero; the ROM therefore correctly discovers Classic/no disk. Only
    // this presentation transport is enabled, never external I/O.
    wire stage_start,stage_put,stage_commit,stage_abort;
    wire [15:0] stage_data;
    wire stage_ready,put_ready,pending,reject,front_bank;
    wire [11:0] stage_count;
    atlas_854_text_mmio regs(.clk(sys_clk),.rst(sys_rst),.cpu_select(selected),.cpu_write(per_write),
        .cpu_addr(mem_addr[1:0]),.cpu_wdata(mem_out),.cpu_rdata(mmio_rdata),
        .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),.stage_abort(stage_abort),
        .stage_data(stage_data),.stage_ready(stage_ready),.put_ready(put_ready),.pending(pending),
        .reject(reject),.stage_count(stage_count));
    atlas_720_text_mode #(.USE_LITERAL_FONT(1)) text_plane(.sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),.stage_abort(stage_abort),.stage_data(stage_data),
        .stage_ready(stage_ready),.put_ready(put_ready),.pending(pending),.reject(reject),.stage_count(stage_count),
        .front_valid(front_valid),.front_bank(front_bank),.hcount(hcount),.vcount(vcount),
        .hs(hs),.vs(vs),.de(de),.r(rgb[23:16]),.g(rgb[15:8]),.b(rgb[7:0]));
endmodule

// Offline isolated ATO2 boundary; not atlas16_top or a board interface.
module atlas_overlay2_cosim_top(
    input logic clk,reset,lease_valid,req_valid,rsp_ready,
    output logic req_ready,rsp_valid,
    input logic [3:0] req_opcode,
    input logic [31:0] req_epoch,req_sequence,
    input logic [3:0] req_pages,
    input logic [16:0] req_address,
    input logic [15:0] req_word,
    input logic [255:0] req_digest,
    output logic [31:0] capability,current_epoch,next_sequence,rsp_epoch,rsp_sequence,
    output logic [3:0] phase,rsp_code,
    output logic [15:0] rsp_word,
    output logic [255:0] verified_digest,
    output logic host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    output logic [16:0] written_words,verified_words,
    output logic [3:0] published_pages,
    output logic [31:0] retires,bank_switches,irq_entries,irq_returns,
    output logic [15:0] signature0,signature1,signature2,signature_done,
    output logic overlay_trap
);
    wire rst=reset;
    wire [4:0] load_cmd;
    wire [3:0] load_pages;
    wire [16:0] load_addr;
    wire [15:0] load_data,verified_read_data;
    atlas_overlay_transport #(.MAX_PAGES(8)) transport(.verified_pin_match(),.*);
    wire [14:0] pc;
    wire [15:0] instruction,ma,mo,selector_rdata;
    wire [2:0] selected_page;
    wire selector_fault,irq_fault,mw,retire;
    logic [15:0] ram[0:16383];
    wire [15:0] din=ma==16'h64a0 ? selector_rdata:(ma<16384?ram[ma[13:0]]:16'd0);
    atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(1'b0),
        .hack_plus(1'b1),.host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),
        .load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(cpu_blocked),
        .load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
        .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),
        .published_pages(published_pages),.pc(pc),.instruction(instruction),
        .selector_write(retire&&mw&&ma==16'h64a0),.selector_wdata(mo),
        .selector_rdata(selector_rdata),.selected_page(selected_page),.selector_fault(selector_fault),
        .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0),.irq_forward(),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
        .clk(clk),.rst(cpu_blocked),.hold(1'b0),.instruction(instruction),.mem_in(din),
        .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(),
        .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),
        .irq_mode(1'b1),.irq_valid(1'b0),.irq_vector(15'd0),.irq_accept(),
        .irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
    assign irq_entries=0;assign irq_returns=0;
    assign overlay_trap=selector_fault||irq_fault||loader_fault;
    always_comb begin
        signature0=0;signature1=0;
        for(integer i=0;i<8;i=i+1)begin
            signature0[i]=ram[40+i]==16'(100+i);
            signature1[i]=ram[50+i]==16'(i==7?12345:101+i);
        end
    end
    assign signature2=ram[9998];
    assign signature_done={13'd0,selected_page};
    always_ff @(posedge clk)begin
        if(rst)begin
            retires<=0;bank_switches<=0;
        end else if(retire)begin
            if(cpu_blocked||!image_ready||phase!=5||overlay_trap)$fatal(1,"unsafe native retirement");
            retires<=retires+1;
            if(mw&&ma==16'h64a0)bank_switches<=bank_switches+1;
            if(mw&&ma<16384)ram[ma[13:0]]<=mo;
        end
    end
endmodule

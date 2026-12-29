// M10-ROMBANK1: opt-in isolated Harvard instruction store.
// No physical MMIO or host address allocation; legacy hack_rom unchanged.
// Synchronous CPU fetch and transactional trusted held loader/readback.
module atlas_instruction_overlay (
    input logic clk,rst,cpu_reset,hack_plus,host_hold,
    input logic [4:0] load_cmd, // one-hot begin/write/check/commit/abort
    input logic [2:0] load_pages,
    input logic [15:0] load_addr,load_data,
    output logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    output logic [15:0] written_words,verified_words,verified_read_data,
    output logic [2:0] published_pages,
    input logic [14:0] pc,
    output logic [15:0] instruction,
    input logic selector_write, // already qualified by *retirement*
    input logic [15:0] selector_wdata,
    output logic [15:0] selector_rdata,
    output logic [1:0] selected_page,
    output logic selector_fault,
    input logic irq_context_valid,irq_request,
    input logic [14:0] irq_vector,
    output logic irq_forward,irq_fault
);
    localparam logic [4:0] BEGIN_LOAD=5'b00001,WRITE_WORD=5'b00010,
        CHECK_WORD=5'b00100,COMMIT=5'b01000,ABORT_LOAD=5'b10000;
    localparam logic [15:0] COMMON_WORDS=16'h6000;
    localparam integer STORE_WORDS=57344;

    logic [15:0] rom_mem[0:STORE_WORDS-1];
    logic [15:0] target_words,expected_word;
    logic [2:0] candidate_pages;
    logic [1:0] bank;
    wire usable=hack_plus&&image_ready&&!cpu_blocked&&!cpu_reset;
    assign cpu_blocked=rst||host_hold||!image_ready;
    assign selected_page=hack_plus&&image_ready?bank:2'd0;
    assign selector_rdata=usable?{14'b0,selected_page}:16'd0;
    assign irq_forward=usable&&irq_request&&irq_vector<15'h6000;
    // The highest valid addressed word is 0xdfff. 0xe000 is only a count.
    wire write_enable=!rst&&host_hold&&load_active&&!verify_pending&&
        load_cmd==WRITE_WORD&&written_words<target_words&&load_addr==written_words;
    wire check_enable=!rst&&host_hold&&load_active&&!verify_pending&&
        load_cmd==CHECK_WORD&&written_words==target_words&&
        verified_words<target_words&&load_addr==verified_words;
    wire [15:0] physical_pc={1'b0,pc}+
        (pc>=15'h6000 ? {1'b0,selected_page,13'b0}:16'd0);
    wire [15:0] read_addr=check_enable?load_addr:physical_pc;
    // The same synchronous read port is used for fetch and verify; the
    // CPU is blocked during verify. No host write may happen during RUN.
    always_ff @(posedge clk) begin
        instruction<=rom_mem[read_addr];
        if(write_enable)rom_mem[load_addr]<=load_data;
    end

    // Publication state is independent of CPU reset. Board reset or
    // an unsuccessful candidate clears eligibility, not the physical bits.
    task automatic fail_candidate;
        begin
            image_ready<=0;load_active<=0;verify_pending<=0;
            published_pages<=0;candidate_pages<=0;loader_fault<=1;
        end
    endtask
    always_ff @(posedge clk) begin
        if(rst)begin
            image_ready<=0;load_active<=0;verify_pending<=0;loader_fault<=0;
            written_words<=0;verified_words<=0;verified_read_data<=0;published_pages<=0;
            candidate_pages<=0;target_words<=0;expected_word<=0;
        end else if(!host_hold)begin
            // Early release cannot run a partially loaded image.
            if(load_active)fail_candidate();
            // Ignore even malformed live host commands. Never destroy
            // a published running image because of a stray write.
            else if(load_cmd!=0)loader_fault<=1;
        end else if(verify_pending)begin
            if(load_cmd!=0||instruction!==expected_word)fail_candidate();
            else begin
                verified_words<=verified_words+16'd1;verified_read_data<=instruction;verify_pending<=0;
            end
        end else if(load_cmd!=0)begin
            case(load_cmd)
                BEGIN_LOAD:begin
                    if(load_active||load_pages<1||load_pages>4)fail_candidate();
                    else begin
                        image_ready<=0;published_pages<=0;
                        candidate_pages<=load_pages;
                        target_words<=COMMON_WORDS+{load_pages,13'b0};
                        written_words<=0;verified_words<=0;verified_read_data<=0;expected_word<=0;
                        load_active<=1;loader_fault<=0;
                    end
                end
                WRITE_WORD:begin
                    if(write_enable)written_words<=written_words+16'd1;
                    else fail_candidate();
                end
                CHECK_WORD:begin
                    if(check_enable)begin expected_word<=load_data;verify_pending<=1;end
                    else fail_candidate();
                end
                COMMIT:begin
                    if(load_active&&written_words==target_words&&verified_words==target_words)begin
                        image_ready<=1;published_pages<=candidate_pages;
                        load_active<=0;candidate_pages<=0;loader_fault<=0;
                    end else fail_candidate();
                end
                ABORT_LOAD:begin
                    // Explicit cancellation during a held candidate revokes
                    // all pages; no silent preservation of mixed data.
                    image_ready<=0;published_pages<=0;candidate_pages<=0;
                    load_active<=0;verify_pending<=0;loader_fault<=0;
                end
                default:fail_candidate();
            endcase
        end
    end

    always_ff @(posedge clk) begin
        if(rst||cpu_reset||cpu_blocked||!hack_plus)begin
            bank<=0;selector_fault<=0;irq_fault<=0;
        end else begin
            if(selector_write)begin
                if(pc<15'h6000&&!irq_context_valid&&selector_wdata<16'd4&&
                    {1'b0,selector_wdata[1:0]}<published_pages)
                    bank<=selector_wdata[1:0];
                else selector_fault<=1;
            end
            if(irq_request&&irq_vector>=15'h6000)irq_fault<=1;
        end
    end
endmodule

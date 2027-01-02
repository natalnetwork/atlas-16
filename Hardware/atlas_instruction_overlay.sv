// M10-ROMBANK1: opt-in isolated Harvard instruction store.
// No physical MMIO or host address allocation; legacy hack_rom unchanged.
// Synchronous CPU fetch and transactional trusted held loader/readback.
module atlas_instruction_overlay #(
    parameter integer MAX_PAGES=4, // supported profiles: 4 (default), 8
    parameter integer ALLOW_CLASSIC_FLAT=0 // opt-in; original physical profiles unchanged
) (
    input logic clk,rst,cpu_reset,hack_plus,host_hold,
    input logic [4:0] load_cmd, // one-hot begin/write/check/commit/abort
    input logic [$clog2(MAX_PAGES+1)-1:0] load_pages,
    input logic [$clog2(24576+8192*MAX_PAGES+1)-1:0] load_addr,
    input logic [15:0] load_data,
    output logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    output logic [$clog2(24576+8192*MAX_PAGES+1)-1:0] written_words,verified_words,
    output logic [15:0] verified_read_data,
    output logic [$clog2(MAX_PAGES+1)-1:0] published_pages,
    input logic [14:0] pc,
    output logic [15:0] instruction,
    input logic selector_write, // already qualified by *retirement*
    input logic [15:0] selector_wdata,
    output logic [15:0] selector_rdata,
    output logic [$clog2(MAX_PAGES)-1:0] selected_page,
    output logic selector_fault,
    input logic irq_context_valid,irq_request,
    input logic [14:0] irq_vector,
    output logic irq_forward,irq_fault
);
    // SV2005: keep derived constants local to avoid overrideable widths.
    localparam integer STORE_WORDS=24576+8192*MAX_PAGES;
    localparam integer ADDR_WIDTH=$clog2(STORE_WORDS+1);
    localparam integer PAGE_COUNT_WIDTH=$clog2(MAX_PAGES+1);
    localparam integer BANK_WIDTH=$clog2(MAX_PAGES);
    localparam logic [4:0] BEGIN_LOAD=5'b00001,WRITE_WORD=5'b00010,
        CHECK_WORD=5'b00100,COMMIT=5'b01000,ABORT_LOAD=5'b10000;
    localparam logic [ADDR_WIDTH-1:0] COMMON_WORDS=24576;

    logic [15:0] rom_mem[0:STORE_WORDS-1];
    logic [ADDR_WIDTH-1:0] target_words;
    logic [15:0] expected_word;
    logic [PAGE_COUNT_WIDTH-1:0] candidate_pages;
    logic [BANK_WIDTH-1:0] bank;
    // A mode is pinned at BEGIN and COMMIT only in the new opt-in
    // profile. This is a store boundary, not host/image authority.
    logic candidate_plus,published_plus;
    wire mode_candidate_ok=!ALLOW_CLASSIC_FLAT||candidate_plus==hack_plus;
    wire mode_published_ok=!ALLOW_CLASSIC_FLAT||published_plus==hack_plus;
    wire usable=hack_plus&&image_ready&&!cpu_blocked&&!cpu_reset;
    assign cpu_blocked=rst||host_hold||!image_ready||!mode_published_ok;
    assign selected_page=hack_plus&&image_ready?bank:'0;
    assign selector_rdata=usable?{{(16-BANK_WIDTH){1'b0}},selected_page}:16'd0;
    assign irq_forward=usable&&irq_request&&irq_vector<15'h6000;
    // STORE_WORDS is a count: highest valid address is STORE_WORDS-1.
    wire write_enable=!rst&&host_hold&&load_active&&!verify_pending&&mode_candidate_ok&&
        load_cmd==WRITE_WORD&&written_words<target_words&&load_addr==written_words;
    wire check_enable=!rst&&host_hold&&load_active&&!verify_pending&&mode_candidate_ok&&
        load_cmd==CHECK_WORD&&written_words==target_words&&
        verified_words<target_words&&load_addr==verified_words;
    wire [ADDR_WIDTH-1:0] physical_pc={{(ADDR_WIDTH-15){1'b0}},pc}+
        (pc>=15'h6000 ? {{(ADDR_WIDTH-BANK_WIDTH-13){1'b0}},selected_page,13'b0}:'0);
    wire [ADDR_WIDTH-1:0] read_addr=check_enable?load_addr:physical_pc;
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
            candidate_plus<=0;published_plus<=0;
        end
    endtask
    always_ff @(posedge clk) begin
        if(rst)begin
            image_ready<=0;load_active<=0;verify_pending<=0;loader_fault<=0;
            written_words<=0;verified_words<=0;verified_read_data<=0;published_pages<=0;
            candidate_pages<=0;target_words<=0;expected_word<=0;
            candidate_plus<=0;published_plus<=0;
        end else if((load_active&&!mode_candidate_ok)||(image_ready&&!mode_published_ok))begin
            // Board reset usually precedes the latched mode change.
            // Even an unexpected change cannot expose a stale image.
            fail_candidate();
        end else if(!host_hold)begin
            // Early release cannot run a partially loaded image.
            if(load_active)fail_candidate();
            // Ignore even malformed live host commands. Never destroy
            // a published running image because of a stray write.
            else if(load_cmd!=0)loader_fault<=1;
        end else if(verify_pending)begin
            if(load_cmd!=0||instruction!==expected_word)fail_candidate();
            else begin
                verified_words<=verified_words+1'b1;verified_read_data<=instruction;verify_pending<=0;
            end
        end else if(load_cmd!=0)begin
            case(load_cmd)
                BEGIN_LOAD:begin
                    if(load_active||load_pages<1||load_pages>PAGE_COUNT_WIDTH'(MAX_PAGES)||
                       (ALLOW_CLASSIC_FLAT&&!hack_plus&&load_pages!=1))fail_candidate();
                    else begin
                        image_ready<=0;published_pages<=0;
                        candidate_pages<=load_pages;candidate_plus<=hack_plus;
                        target_words<=COMMON_WORDS+{load_pages,13'b0};
                        written_words<=0;verified_words<=0;verified_read_data<=0;expected_word<=0;
                        load_active<=1;loader_fault<=0;
                    end
                end
                WRITE_WORD:begin
                    if(write_enable)written_words<=written_words+1'b1;
                    else fail_candidate();
                end
                CHECK_WORD:begin
                    if(check_enable)begin expected_word<=load_data;verify_pending<=1;end
                    else fail_candidate();
                end
                COMMIT:begin
                    if(load_active&&written_words==target_words&&verified_words==target_words)begin
                        image_ready<=1;published_pages<=candidate_pages;published_plus<=candidate_plus;
                        load_active<=0;candidate_pages<=0;loader_fault<=0;
                    end else fail_candidate();
                end
                ABORT_LOAD:begin
                    // Explicit cancellation during a held candidate revokes
                    // all pages; no silent preservation of mixed data.
                    image_ready<=0;published_pages<=0;candidate_pages<=0;
                    load_active<=0;verify_pending<=0;loader_fault<=0;
                    candidate_plus<=0;published_plus<=0;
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
                if(pc<15'h6000&&!irq_context_valid&&selector_wdata<16'(MAX_PAGES)&&
                    selector_wdata<{{(16-PAGE_COUNT_WIDTH){1'b0}},published_pages})
                    bank<=selector_wdata[BANK_WIDTH-1:0];
                else selector_fault<=1;
            end
            if(irq_request&&irq_vector>=15'h6000)irq_fault<=1;
        end
    end
endmodule

// Isolated ATC1 candidate for a Classic-only trusted lease. Same real
// store/SHA protocol as ATO2; distinct capability and independent authority.
// No HPS address, native file grant or DDR aperture is assigned here.
module atlas_classic_transport(
    input logic clk,rst,lease_valid,classic_mode,
    input logic [255:0] trusted_digest, // from a trusted Classic supervisor, not request
    input logic req_valid,
    output logic req_ready,
    input logic [3:0] req_opcode,
    input logic [31:0] req_epoch,req_sequence,
    input logic [3:0] req_pages,
    input logic [16:0] req_address,
    input logic [15:0] req_word,
    input logic [255:0] req_digest,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic [31:0] rsp_epoch,rsp_sequence,
    output logic [3:0] rsp_code,
    output logic [15:0] rsp_word,
    output logic [31:0] capability,current_epoch,next_sequence,
    output logic [3:0] phase,
    output logic [255:0] verified_digest,
    output logic verified_pin_match,
    output logic host_hold,
    output logic [4:0] load_cmd,
    output logic [3:0] load_pages,
    output logic [16:0] load_addr,
    output logic [15:0] load_data,
    input logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    input logic [16:0] written_words,verified_words,
    input logic [15:0] verified_read_data,
    input logic [3:0] published_pages
);
    // Cold reset requires a sampled low before accepting a new rising
    // lease. A mismatch consumes that lease even if the old pin/mode
    // returns. All sources are in the same clock domain.
    logic armed,bound;
    logic [255:0] pin;
    wire active=bound&&lease_valid&&classic_mode&&trusted_digest==pin&&pin!=0&&!rst;
    always_ff @(posedge clk)begin
        if(rst)begin armed<=0;bound<=0;pin<=0;end
        else if(!lease_valid)begin armed<=1;bound<=0;pin<=0;end
        else if(bound)begin
            if(!active)begin bound<=0;pin<=0;end
        end else if(armed)begin
            armed<=0;
            if(classic_mode&&trusted_digest!=0)begin bound<=1;pin<=trusted_digest;end
        end
    end

    // In the existing engine a noncanonical opcode gets a typed error
    // and revokes a pending load. Stale requests keep their old semantics.
    // An attempted malformed command while RUNNING cannot stop the CPU.
    wire bad_begin=req_opcode==4'd2&&(req_pages!=1||req_digest!=pin);
    wire bad_word=req_opcode==4'd3&&(req_word[15]&&req_word[15:13]!=3'b111);
    wire [3:0] qualified_opcode=(bad_begin||bad_word)?4'd0:req_opcode;
    wire inner_rsp_valid,inner_ready;
    wire [255:0] inner_digest;
    assign capability=32'h41544331; // ATC1, never ATO2
    assign req_ready=inner_ready&&active;
    assign rsp_valid=inner_rsp_valid&&active;
    assign verified_digest=active?inner_digest:256'd0;
    assign verified_pin_match=active&&inner_digest==pin;

    atlas_overlay_transport #(.MAX_PAGES(8)) engine(
        .clk(clk),.rst(rst),.lease_valid(active),
        .req_valid(req_valid&&active),.req_ready(inner_ready),
        .req_opcode(qualified_opcode),.req_epoch(req_epoch),.req_sequence(req_sequence),
        .req_pages(req_pages),.req_address(req_address),.req_word(req_word),.req_digest(req_digest),
        .rsp_valid(inner_rsp_valid),.rsp_ready(rsp_ready&&active),.rsp_epoch(rsp_epoch),.rsp_sequence(rsp_sequence),
        .rsp_code(rsp_code),.rsp_word(rsp_word),.capability(),.current_epoch(current_epoch),.next_sequence(next_sequence),
        .phase(phase),.verified_digest(inner_digest),.verified_pin_match(),.host_hold(host_hold),
        .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
        .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),
        .loader_fault(loader_fault),.written_words(written_words),.verified_words(verified_words),
        .verified_read_data(verified_read_data),.published_pages(published_pages));
endmodule

// Separate source-only candidate: one typed overlay engine and one SHA
// implementation for mutually exclusive native and original Hack modes.
// No physical MMIO or provider grant. Existing fitted profile unchanged.
// Mode and both trusted lease sources are synchronous in this domain.
module atlas_mode_bound_overlay_transport #(
    parameter logic [255:0] NATIVE_SHA=0
)(
    input logic clk,rst,classic_mode,native_lease,classic_lease,
    input logic [255:0] classic_trusted_digest,
    input logic native_req_valid,
    output logic native_req_ready,
    input logic [3:0] native_req_opcode,
    input logic [31:0] native_req_epoch,native_req_sequence,
    input logic [3:0] native_req_pages,
    input logic [16:0] native_req_address,
    input logic [15:0] native_req_word,
    input logic [255:0] native_req_digest,
    output logic native_rsp_valid,
    input logic native_rsp_ready,
    output logic [31:0] native_rsp_epoch,native_rsp_sequence,
    output logic [3:0] native_rsp_code,
    output logic [15:0] native_rsp_word,
    output logic [31:0] native_capability,native_current_epoch,native_next_sequence,
    output logic [3:0] native_phase,
    output logic [255:0] native_verified_digest,
    output logic native_verified_pin_match,
    input logic classic_req_valid,
    output logic classic_req_ready,
    input logic [3:0] classic_req_opcode,
    input logic [31:0] classic_req_epoch,classic_req_sequence,
    input logic [3:0] classic_req_pages,
    input logic [16:0] classic_req_address,
    input logic [15:0] classic_req_word,
    input logic [255:0] classic_req_digest,
    output logic classic_rsp_valid,
    input logic classic_rsp_ready,
    output logic [31:0] classic_rsp_epoch,classic_rsp_sequence,
    output logic [3:0] classic_rsp_code,
    output logic [15:0] classic_rsp_word,
    output logic [31:0] classic_capability,classic_current_epoch,classic_next_sequence,
    output logic [3:0] classic_phase,
    output logic [255:0] classic_verified_digest,
    output logic classic_verified_pin_match,
    output logic native_session_active,classic_session_active,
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
    logic armed,bound,bound_classic;
    logic [255:0] classic_pin;
    wire active=bound&&!rst&&classic_mode==bound_classic&&
        (bound_classic?(classic_lease&&!native_lease&&classic_pin!=0&&classic_trusted_digest==classic_pin):
                       (native_lease&&!classic_lease&&NATIVE_SHA!=0));
    wire active_native=active&&!bound_classic;
    wire active_classic=active&&bound_classic;
    assign native_session_active=active_native;
    assign classic_session_active=active_classic;
    always_ff @(posedge clk)begin
        if(rst)begin armed<=0;bound<=0;bound_classic<=0;classic_pin<=0;end
        else if(!native_lease&&!classic_lease)begin
            armed<=1;bound<=0;bound_classic<=0;classic_pin<=0;
        end else if(bound)begin
            if(!active)begin armed<=0;bound<=0;classic_pin<=0;end
        end else if(armed)begin
            armed<=0;
            if(!classic_mode&&native_lease&&!classic_lease&&NATIVE_SHA!=0)begin
                bound<=1;bound_classic<=0;classic_pin<=0;
            end else if(classic_mode&&classic_lease&&!native_lease&&classic_trusted_digest!=0)begin
                bound<=1;bound_classic<=1;classic_pin<=classic_trusted_digest;
            end
        end
    end

    wire [3:0] opcode=bound_classic?classic_req_opcode:native_req_opcode;
    wire [3:0] pages=bound_classic?classic_req_pages:native_req_pages;
    wire [15:0] word_value=bound_classic?classic_req_word:native_req_word;
    wire [255:0] digest=bound_classic?classic_req_digest:native_req_digest;
    wire bad_begin=opcode==4'd2&&(bound_classic?
        (pages!=1||digest!=classic_pin):(pages!=8||digest!=NATIVE_SHA));
    wire bad_classic_word=bound_classic&&opcode==4'd3&&word_value[15]&&word_value[15:13]!=3'b111;
    wire [3:0] qualified_opcode=(bad_begin||bad_classic_word)?4'd0:opcode;
    wire engine_req_ready,engine_rsp_valid,engine_pin_match;
    wire [31:0] engine_epoch,engine_sequence,engine_rsp_epoch,engine_rsp_sequence;
    wire [3:0] engine_phase,engine_rsp_code;
    wire [15:0] engine_rsp_word;
    wire [255:0] engine_digest;
    // Both interfaces have immutable distinct capability IDs; responses
    // and transient identity are visible only to the bound endpoint.
    assign native_capability=32'h41544f32;
    assign classic_capability=32'h41544331;
    assign native_req_ready=active_native&&engine_req_ready;
    assign native_rsp_valid=active_native&&engine_rsp_valid;
    assign native_rsp_epoch=active_native?engine_rsp_epoch:32'd0;
    assign native_rsp_sequence=active_native?engine_rsp_sequence:32'd0;
    assign native_rsp_code=active_native?engine_rsp_code:4'd0;
    assign native_rsp_word=active_native?engine_rsp_word:16'd0;
    assign native_current_epoch=active_native?engine_epoch:32'd0;
    assign native_next_sequence=active_native?engine_sequence:32'd0;
    assign native_phase=active_native?engine_phase:4'd6;
    assign native_verified_digest=active_native?engine_digest:256'd0;
    assign classic_req_ready=active_classic&&engine_req_ready;
    assign classic_rsp_valid=active_classic&&engine_rsp_valid;
    assign classic_rsp_epoch=active_classic?engine_rsp_epoch:32'd0;
    assign classic_rsp_sequence=active_classic?engine_rsp_sequence:32'd0;
    assign classic_rsp_code=active_classic?engine_rsp_code:4'd0;
    assign classic_rsp_word=active_classic?engine_rsp_word:16'd0;
    assign classic_current_epoch=active_classic?engine_epoch:32'd0;
    assign classic_next_sequence=active_classic?engine_sequence:32'd0;
    assign classic_phase=active_classic?engine_phase:4'd6;
    assign classic_verified_digest=active_classic?engine_digest:256'd0;
    assign native_verified_pin_match=active_native&&engine_pin_match;
    assign classic_verified_pin_match=active_classic&&engine_digest==classic_pin;

    // Only one engine instance. The native compile-time pin remains
    // fixed; Classic qualifies the actual readback digest against its
    // independently bound per-lease pin, never against incoming BEGIN.
    atlas_overlay_transport #(.MAX_PAGES(8),.AUTHORITY_SHA(NATIVE_SHA)) engine(
        .clk(clk),.rst(rst),.lease_valid(active),
        .req_valid((active_native&&native_req_valid)||(active_classic&&classic_req_valid)),.req_ready(engine_req_ready),
        .req_opcode(qualified_opcode),.req_epoch(bound_classic?classic_req_epoch:native_req_epoch),
        .req_sequence(bound_classic?classic_req_sequence:native_req_sequence),
        .req_pages(pages),.req_address(bound_classic?classic_req_address:native_req_address),.req_word(word_value),.req_digest(digest),
        .rsp_valid(engine_rsp_valid),.rsp_ready((active_native&&native_rsp_ready)||(active_classic&&classic_rsp_ready)),
        .rsp_epoch(engine_rsp_epoch),.rsp_sequence(engine_rsp_sequence),.rsp_code(engine_rsp_code),.rsp_word(engine_rsp_word),
        .capability(),.current_epoch(engine_epoch),.next_sequence(engine_sequence),.phase(engine_phase),
        .verified_digest(engine_digest),.verified_pin_match(engine_pin_match),
        .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
        .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
        .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages));
endmodule

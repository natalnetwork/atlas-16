// M10-ROMBANK5: logical same-clock typed command/response protocol.
// Not a physical bus aperture. A trusted supervisor owns lease_valid and
// the pinned image identity. A cold reset requires a fresh external lease.
module atlas_overlay_transport #(
    parameter integer MAX_PAGES=4, // ATO1 default; ATO2 requires an explicit 8
    parameter logic [255:0] AUTHORITY_SHA=0 // optional fixed trusted ROM identity
) (
    input logic clk,rst,lease_valid,
    input logic req_valid,
    output logic req_ready,
    input logic [3:0] req_opcode,
    input logic [31:0] req_epoch,req_sequence,
    input logic [$clog2(MAX_PAGES+1)-1:0] req_pages,
    input logic [$clog2(24576+8192*MAX_PAGES+1)-1:0] req_address,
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
    // This bit is a registered proof of the actual readback SHA, not host input.
    output logic verified_pin_match,
    output logic host_hold,
    output logic [4:0] load_cmd,
    output logic [$clog2(MAX_PAGES+1)-1:0] load_pages,
    output logic [$clog2(24576+8192*MAX_PAGES+1)-1:0] load_addr,
    output logic [15:0] load_data,
    input logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    input logic [$clog2(24576+8192*MAX_PAGES+1)-1:0] written_words,verified_words,
    input logic [15:0] verified_read_data,
    input logic [$clog2(MAX_PAGES+1)-1:0] published_pages
);
    // SV2005: keep derived constants local to avoid overrideable widths.
    localparam integer ADDR_WIDTH=$clog2(24576+8192*MAX_PAGES+1);
    localparam integer PAGE_COUNT_WIDTH=$clog2(MAX_PAGES+1);
    localparam logic [3:0] HALT=1,BEGIN_LOAD=2,WRITE_WORD=3,CHECK_WORD=4,
        COMMIT=5,RUN=6,ABORT_LOAD=7;
    localparam logic [3:0] OK=0,STALE=1,BAD_ARGUMENT=2,BAD_PHASE=3,
        STORE_ERROR=4,HASH_ERROR=5,EXHAUSTED=6;
    localparam logic [3:0] EMPTY=0,WRITING=1,VERIFYING=2,HASHED=3,
        COMMITTED=4,RUNNING=5,FAILED=6;
    localparam logic [255:0] IV=256'h6a09e667bb67ae853c6ef372a54ff53a510e527f9b05688c1f83d9ab5be0cd19;
    typedef enum logic [3:0] {IDLE,ISSUE_STORE,OBSERVE_STORE,CHECK_RESULT,
        HASH_START,HASH_WAIT,PAD_START,PAD_WAIT,ABORT_ISSUE,ABORT_OBSERVE} engine_t;
    engine_t engine;
    logic hold_reg,lease_seen,release_pending;
    logic [3:0] op,abort_code,abort_phase;
    logic [31:0] sequence_latched;
    logic [ADDR_WIDTH-1:0] address_latched,target_words;
    logic [15:0] word_latched,actual_word;
    logic [PAGE_COUNT_WIDTH-1:0] pages_latched,candidate_pages;
    logic [255:0] expected_digest,chain;
    logic [511:0] block_buffer;
    wire sha_busy,sha_done;
    wire [255:0] sha_out;
    wire sha_start=engine==HASH_START||engine==PAD_START;
    // Number of bytes is twice the word count, bit count is 16*words.
    // The full image is a whole number of 512-bit blocks for all legal extents.
    wire [511:0] sha_block=engine==PAD_START?
        {8'h80,440'b0,{(60-ADDR_WIDTH){1'b0}},target_words,4'b0}:block_buffer;
    atlas_sha256_block sha(.clk(clk),.rst(rst||!lease_valid),.start(sha_start),
        .state_in(chain),.block(sha_block),.busy(sha_busy),.done(sha_done),.state_out(sha_out));

    // Capability distinguishes the wire contract even for a short image.
    localparam logic SUPPORTED_PROFILE=MAX_PAGES==4||MAX_PAGES==8;
    assign capability=MAX_PAGES==4?32'h41544f31:MAX_PAGES==8?32'h41544f32:32'd0;
    assign host_hold=hold_reg||!lease_valid||rst||!SUPPORTED_PROFILE;
    assign req_ready=SUPPORTED_PROFILE&&!rst&&lease_valid&&engine==IDLE&&!rsp_valid;
    assign load_pages=pages_latched;
    assign load_addr=address_latched;
    assign load_data=word_latched;
    always_comb begin
        load_cmd=0;
        if(!rst)begin
            // A lease loss wins over every request and every pending reply.
            // Repeated abort under hold is idempotent and revokes even COMMIT.
            if(!lease_valid||engine==ABORT_ISSUE)load_cmd=5'b10000;
            else if(engine==ISSUE_STORE)begin
                case(op)
                    BEGIN_LOAD:load_cmd=5'b00001;
                    WRITE_WORD:load_cmd=5'b00010;
                    CHECK_WORD:load_cmd=5'b00100;
                    COMMIT:load_cmd=5'b01000;
                    default:load_cmd=0;
                endcase
            end
        end
    end
    logic canonical;
    always_comb begin
        case(req_opcode)
            BEGIN_LOAD:canonical=req_pages>=1&&req_pages<=PAGE_COUNT_WIDTH'(MAX_PAGES)&&req_address==0&&req_word==0;
            WRITE_WORD,CHECK_WORD:canonical=req_pages==0&&req_digest==0;
            HALT,COMMIT,RUN,ABORT_LOAD:canonical=req_pages==0&&req_address==0&&req_word==0&&req_digest==0;
            default:canonical=0;
        endcase
    end
    task automatic respond(input logic [3:0] code,input logic [31:0] epoch,seq,input logic [15:0] value);
        begin
            rsp_valid<=1;rsp_code<=code;rsp_epoch<=epoch;rsp_sequence<=seq;rsp_word<=value;
            engine<=IDLE;
        end
    endtask
    task automatic revoke(input logic [3:0] code,final_phase);
        begin
            hold_reg<=1;release_pending<=0;verified_digest<=0;verified_pin_match<=0;
            abort_code<=code;abort_phase<=final_phase;engine<=ABORT_ISSUE;
        end
    endtask
    always_ff @(posedge clk)begin
        if(rst)begin
            engine<=IDLE;phase<=EMPTY;hold_reg<=1;lease_seen<=0;release_pending<=0;
            current_epoch<=0;next_sequence<=0;
            rsp_valid<=0;rsp_code<=0;rsp_epoch<=0;rsp_sequence<=0;rsp_word<=0;
            op<=0;sequence_latched<=0;abort_code<=0;abort_phase<=0;
            pages_latched<=0;address_latched<=0;word_latched<=0;candidate_pages<=0;
            target_words<=0;actual_word<=0;expected_digest<=0;chain<=IV;block_buffer<=0;verified_digest<=0;verified_pin_match<=0;
        end else if(!lease_valid)begin
            // Volatile epoch: never wrap. A board reset changes the outer
            // session and must be accompanied by externally flushed transport.
            if(lease_seen)begin
                if(current_epoch!=32'hffffffff)current_epoch<=current_epoch+32'd1;
                phase<=FAILED;
            end
            lease_seen<=0;engine<=IDLE;hold_reg<=1;release_pending<=0;
            next_sequence<=0;rsp_valid<=0;verified_digest<=0;verified_pin_match<=0;chain<=IV;block_buffer<=0;
        end else begin
            lease_seen<=1;
            if(rsp_valid)begin
                if(rsp_ready)begin
                    rsp_valid<=0;
                    if(release_pending)begin
                        release_pending<=0;
                        if(image_ready&&!load_active&&published_pages==candidate_pages&&!loader_fault)begin
                            hold_reg<=0;phase<=RUNNING;
                        end else begin hold_reg<=1;phase<=FAILED;verified_digest<=0;verified_pin_match<=0;end
                    end
                end
            end else case(engine)
                IDLE:if(req_valid&&req_ready)begin
                    if(req_epoch!=current_epoch||req_sequence!=next_sequence)begin
                        // Stale/duplicate responses never change the epoch,
                        // sequence, memory, or the current run/hold state.
                        respond(STALE,current_epoch,req_sequence,0);
                    end else begin
                        sequence_latched<=req_sequence;
                        op<=req_opcode;pages_latched<=req_pages;
                        address_latched<=req_address;word_latched<=req_word;
                        if(req_opcode==HALT&&canonical&&current_epoch!=32'hffffffff)begin
                            current_epoch<=current_epoch+32'd1;next_sequence<=0;
                            revoke(OK,EMPTY);
                        end else if(next_sequence==32'hffffffff||req_opcode==HALT)begin
                            // Malformed HALT is not allowed to stop live code.
                            if(next_sequence!=32'hffffffff)next_sequence<=next_sequence+32'd1;
                            if(phase==RUNNING)respond(canonical?EXHAUSTED:BAD_ARGUMENT,current_epoch,req_sequence,0);
                            else revoke(canonical?EXHAUSTED:BAD_ARGUMENT,FAILED);
                        end else begin
                            next_sequence<=next_sequence+32'd1;
                            if(phase==RUNNING)respond(BAD_PHASE,current_epoch,req_sequence,0);
                            else if(!canonical)revoke(BAD_ARGUMENT,FAILED);
                            else case(req_opcode)
                                BEGIN_LOAD:if(phase==EMPTY&&cpu_blocked&&!image_ready&&!load_active)begin
                                    candidate_pages<=req_pages;target_words<=ADDR_WIDTH'(24576)+{req_pages,13'b0};
                                    expected_digest<=req_digest;chain<=IV;block_buffer<=0;verified_digest<=0;verified_pin_match<=0;
                                    engine<=ISSUE_STORE;
                                end else revoke(BAD_PHASE,FAILED);
                                WRITE_WORD:if(phase!=WRITING)revoke(BAD_PHASE,FAILED);
                                    else if(req_address!=written_words||written_words>=target_words)revoke(BAD_ARGUMENT,FAILED);
                                    else engine<=ISSUE_STORE;
                                CHECK_WORD:if(phase!=VERIFYING)revoke(BAD_PHASE,FAILED);
                                    else if(req_address!=verified_words||verified_words>=target_words)revoke(BAD_ARGUMENT,FAILED);
                                    else engine<=ISSUE_STORE;
                                COMMIT:if(phase==HASHED&&verified_digest==expected_digest&&cpu_blocked)engine<=ISSUE_STORE;
                                    else revoke(BAD_PHASE,FAILED);
                                RUN:if(phase==COMMITTED&&image_ready&&!load_active&&cpu_blocked&&!loader_fault&&published_pages==candidate_pages&&verified_digest==expected_digest)begin
                                    // Do not release at request or response generation;
                                    // the trusted host must actually consume the reply.
                                    release_pending<=1;respond(OK,current_epoch,req_sequence,0);
                                end else revoke(BAD_PHASE,FAILED);
                                ABORT_LOAD:revoke(OK,EMPTY);
                                default:revoke(BAD_ARGUMENT,FAILED);
                            endcase
                        end
                    end
                end
                ISSUE_STORE:engine<=OBSERVE_STORE;
                OBSERVE_STORE:begin
                    if(loader_fault||!cpu_blocked)revoke(STORE_ERROR,FAILED);
                    else case(op)
                        BEGIN_LOAD:if(load_active&&!image_ready&&written_words==0&&verified_words==0)begin
                            phase<=WRITING;respond(OK,current_epoch,sequence_latched,0);
                        end else revoke(STORE_ERROR,FAILED);
                        WRITE_WORD:if(load_active&&!image_ready&&written_words==address_latched+1'b1)begin
                            if(written_words==target_words)phase<=VERIFYING;
                            respond(OK,current_epoch,sequence_latched,0);
                        end else revoke(STORE_ERROR,FAILED);
                        CHECK_WORD:if(load_active&&!image_ready&&verify_pending)engine<=CHECK_RESULT;
                            else revoke(STORE_ERROR,FAILED);
                        COMMIT:if(image_ready&&!load_active&&published_pages==candidate_pages&&verified_words==target_words)begin
                            phase<=COMMITTED;respond(OK,current_epoch,sequence_latched,0);
                        end else revoke(STORE_ERROR,FAILED);
                        default:revoke(STORE_ERROR,FAILED);
                    endcase
                end
                CHECK_RESULT:begin
                    if(loader_fault||!load_active||image_ready||verify_pending||!cpu_blocked||
                       verified_words!=address_latched+1'b1||verified_read_data!=word_latched)
                        revoke(STORE_ERROR,FAILED);
                    else begin
                        // Hash the *observed* readback, not the incoming word.
                        // Logical words are LE, SHA's block byte order is BE.
                        block_buffer[511-16*address_latched[4:0]-:16]<=
                            {verified_read_data[7:0],verified_read_data[15:8]};
                        actual_word<=verified_read_data;
                        if(address_latched[4:0]==31)engine<=HASH_START;
                        else respond(OK,current_epoch,sequence_latched,verified_read_data);
                    end
                end
                HASH_START:if(!sha_busy)engine<=HASH_WAIT;else revoke(STORE_ERROR,FAILED);
                HASH_WAIT:if(sha_done)begin
                    chain<=sha_out;block_buffer<=0;
                    if(verified_words==target_words)engine<=PAD_START;
                    else respond(OK,current_epoch,sequence_latched,actual_word);
                end
                PAD_START:if(!sha_busy)engine<=PAD_WAIT;else revoke(STORE_ERROR,FAILED);
                PAD_WAIT:if(sha_done)begin
                    if(sha_out==expected_digest&&verified_words==target_words&&load_active&&!image_ready&&!loader_fault&&cpu_blocked)begin
                        phase<=HASHED;verified_digest<=sha_out;
                        verified_pin_match<=AUTHORITY_SHA!=0 && sha_out==AUTHORITY_SHA;
                        respond(OK,current_epoch,sequence_latched,actual_word);
                    end else revoke(HASH_ERROR,FAILED);
                end
                ABORT_ISSUE:engine<=ABORT_OBSERVE;
                ABORT_OBSERVE:begin
                    if(cpu_blocked&&!image_ready&&!load_active&&!verify_pending)begin
                        phase<=abort_phase;respond(abort_code,current_epoch,sequence_latched,0);
                    end else begin phase<=FAILED;respond(STORE_ERROR,current_epoch,sequence_latched,0);end
                end
                default:revoke(STORE_ERROR,FAILED);
            endcase
        end
    end
endmodule

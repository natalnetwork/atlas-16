// Isolated SHA-256 stream candidate for bounded AtlasDOS content hashing.
// No MMIO, bus-master, or owner authorization here. Not in production tops.
// Canonical byte order: low byte of data word first; 01 only for final odd byte.
// begin/finish are one-cycle commands; finish allowed only when word_ready.
// word_valid may be held across backpressure, with data/keep stable.
module atlas_sha256_stream(
    input logic clk,rst,cancel,begin_msg,finish_msg,
    input logic [22:0] length,
    input logic word_valid,
    input logic [15:0] word_data,
    input logic [1:0] word_keep,
    output logic word_ready,active,digest_valid,error,
    output logic [255:0] digest
);
    localparam logic [255:0] IV=256'h6a09e667bb67ae853c6ef372a54ff53a510e527f9b05688c1f83d9ab5be0cd19;
    typedef enum logic [2:0] {IDLE,RX,PAD,LAUNCH,COMPLETE,DONE,FAIL} state_t;
    typedef enum logic [1:0] {MESSAGE, MORE_PAD, FINAL_PAD} block_kind_t;
    state_t state;
    block_kind_t kind;
    logic [22:0] total,received;
    logic [5:0] used;
    logic marker;
    wire [511:0] buffer;
    logic [255:0] chain;
    wire [22:0] remaining=total-received;
    wire [63:0] bit_length={38'b0,total,3'b0};
    wire [7:0] pad_byte=marker?8'h80:
        (kind==FINAL_PAD && used>=6'd56) ? bit_length[63-8*used[2:0]-:8] : 8'h00;
    wire terminal=(state==IDLE||state==DONE||state==FAIL);
    wire command_fault=(begin_msg&&(finish_msg||word_valid||!terminal||length>23'd4194304)) ||
        (finish_msg&&(word_valid||state!=RX||received!=total));
    wire bad_word=state==RX&&word_valid&&!begin_msg&&!finish_msg&&
        !((word_keep==2'b11&&remaining>=23'd2)||(word_keep==2'b01&&remaining==23'd1));
    wire compressor_done;
    // Fixed 16-bit slots avoid a variable 512-bit shift network on every byte.
    // The slot decoder and two local byte enables are shared by message and pad.
    wire erase_slots=rst||cancel||command_fault||bad_word||
        (begin_msg&&terminal)||(state==COMPLETE&&compressor_done);
    for(genvar k=0;k<32;k++)begin: lanes
        logic [15:0] slot;
        assign buffer[511-16*k-:16]=slot;
        always_ff @(posedge clk)begin
            if(erase_slots)slot<=0;
            else if(used[5:1]==5'(k))begin
                if(state==RX&&word_valid)begin
                    slot[15:8]<=word_data[7:0];
                    slot[7:0]<=(word_keep==2'b11)?word_data[15:8]:8'b0;
                end else if(state==PAD)begin
                    if(used[0])slot[7:0]<=pad_byte;
                    else slot[15:8]<=pad_byte;
                end
            end
        end
    end
    wire [255:0] compressed;
    atlas_sha256_block compressor(
        .clk(clk),.rst(rst||cancel||terminal||command_fault||bad_word),
        .start(state==LAUNCH),.state_in(chain),.block(buffer),
        .busy(),.done(compressor_done),.state_out(compressed)
    );
    assign active=!terminal&&!rst&&!cancel;
    assign word_ready=state==RX&&!begin_msg&&!finish_msg&&!rst&&!cancel;
    assign digest_valid=state==DONE&&!rst&&!cancel;
    assign digest=digest_valid?chain:256'b0;
    assign error=state==FAIL&&!rst&&!cancel;
    always_ff @(posedge clk)begin
        // Every fault/cancel invalidates the digest and erases current data.
        if(rst||cancel||command_fault||bad_word)begin
            state<=(rst||cancel)?IDLE:FAIL;
            total<=0;received<=0;used<=0;marker<=0;kind<=MESSAGE;
            chain<=0;
        end else if(begin_msg&&terminal)begin
            state<=RX;total<=length;received<=0;used<=0;marker<=0;kind<=MESSAGE;
            chain<=IV;
        end else case(state)
            RX:begin
                if(finish_msg)begin
                    marker<=1;kind<=(used<=6'd55) ? FINAL_PAD : MORE_PAD;state<=PAD;
                end else if(word_valid)begin
                    if(word_keep==2'b11)begin
                        received<=received+23'd2;
                        used<=used+6'd2;
                        if(used==6'd62)state<=LAUNCH;
                    end else begin
                        received<=received+23'd1;
                        used<=used+6'd1;
                    end
                end
            end
            PAD:begin
                marker<=0;
                used<=used+6'd1;
                if(used==6'd63)state<=LAUNCH;
            end
            LAUNCH:state<=COMPLETE;
            COMPLETE:if(compressor_done)begin
                chain<=compressed;used<=0;
                case(kind)
                    MESSAGE:state<=RX;
                    MORE_PAD:begin kind<=FINAL_PAD;state<=PAD;end
                    FINAL_PAD:begin state<=DONE;total<=0;received<=0;end
                    default:begin state<=FAIL;chain<=0;total<=0;received<=0;end
                endcase
            end
            default:begin end
        endcase
    end
endmodule

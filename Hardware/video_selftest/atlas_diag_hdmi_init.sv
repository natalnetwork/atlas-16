// FPGA-only diagnostic HDMI register writer, targeting the existing
// DE10-Nano ADV7513 configuration in Hardware/I2C_HDMI_Config.v.
// Register/value pairs from that board-specific configuration; independent
// open-drain write-only I2C sequencer, ACK and released-SCL wait/timeout.
// This is not a physical HDMI/SI/timing signoff. No HPS access.
module atlas_diag_hdmi_init #(
    parameter integer HALF_PERIOD=250, // 50 MHz -> 5 us phase advance
    parameter integer WAIT_TICKS=4000
)(
    input logic clk,rst,
    input logic scl_in,sda_in,
    output logic scl_low,sda_low,
    output logic ready,failed
);
    typedef enum logic [3:0] {START_WAIT,START_HOLD,BIT_LOW,BIT_RISE,BIT_HIGH,
        ACK_LOW,ACK_RISE,ACK_HIGH,STOP_LOW,STOP_RISE,STOP_RELEASE,DONE,FAIL} state_t;
    state_t state;
    logic [15:0] divider,wait_ticks;
    logic [5:0] index;
    logic [1:0] byte_index;
    logic [2:0] bit_index;
    logic nack;
    (* async_reg = "true" *) logic [1:0] scl_sync,sda_sync;
    logic [15:0] regpair;
    logic [7:0] tx_byte;
    wire tick=divider==HALF_PERIOD-1;
    always_comb case(index)
        6'd0: regpair=16'h9803;
        6'd1: regpair=16'h0100;
        6'd2: regpair=16'h0218;
        6'd3: regpair=16'h0300;
        6'd4: regpair=16'h1470;
        6'd5: regpair=16'h1520;
        6'd6: regpair=16'h1630;
        6'd7: regpair=16'h1846;
        6'd8: regpair=16'h4080;
        6'd9: regpair=16'h4110;
        6'd10: regpair=16'h49A8;
        6'd11: regpair=16'h5510;
        6'd12: regpair=16'h5608;
        6'd13: regpair=16'h96F6;
        6'd14: regpair=16'h7307;
        6'd15: regpair=16'h761F;
        6'd16: regpair=16'h9803;
        6'd17: regpair=16'h9902;
        6'd18: regpair=16'h9AE0;
        6'd19: regpair=16'h9C30;
        6'd20: regpair=16'h9D61;
        6'd21: regpair=16'hA2A4;
        6'd22: regpair=16'hA3A4;
        6'd23: regpair=16'hA504;
        6'd24: regpair=16'hAB40;
        6'd25: regpair=16'hAF16;
        6'd26: regpair=16'hBA60;
        6'd27: regpair=16'hD1FF;
        6'd28: regpair=16'hDE10;
        6'd29: regpair=16'hE460;
        6'd30: regpair=16'hFA7D;
        default: regpair=16'h0000;
    endcase
    always_comb case(byte_index)
        0: tx_byte=8'h72; // ADV7513 write address
        1: tx_byte=regpair[15:8];
        default: tx_byte=regpair[7:0];
    endcase
    always_comb begin
        scl_low=0; sda_low=0;
        if(!rst) case(state)
            START_HOLD: sda_low=1;
            BIT_LOW: begin scl_low=1; sda_low=!tx_byte[bit_index]; end
            BIT_RISE,BIT_HIGH: sda_low=!tx_byte[bit_index];
            ACK_LOW: scl_low=1;
            STOP_LOW: begin scl_low=1; sda_low=1; end
            STOP_RISE: sda_low=1;
            default: ;
        endcase
    end
    assign ready=!rst && state==DONE;
    assign failed=!rst && state==FAIL;
    always_ff @(posedge clk) begin
        if(rst) begin
            state<=START_WAIT; divider<=0; wait_ticks<=0; index<=0; byte_index<=0; bit_index<=7;
            nack<=0; scl_sync<=0; sda_sync<=0;
        end else begin
            scl_sync<={scl_sync[0],scl_in}; sda_sync<={sda_sync[0],sda_in};
            divider<=tick?16'b0:divider+1'b1;
            if(tick) case(state)
                START_WAIT: if(scl_sync[1] && sda_sync[1]) begin
                    state<=START_HOLD; wait_ticks<=0; byte_index<=0; bit_index<=7;
                end else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                else wait_ticks<=wait_ticks+1'b1;
                START_HOLD: state<=BIT_LOW;
                BIT_LOW: begin state<=BIT_RISE; wait_ticks<=0; end
                BIT_RISE: if(scl_sync[1]) begin state<=BIT_HIGH; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                BIT_HIGH: if(bit_index==0) state<=ACK_LOW;
                    else begin bit_index<=bit_index-1'b1; state<=BIT_LOW; end
                ACK_LOW: begin state<=ACK_RISE; wait_ticks<=0; end
                ACK_RISE: if(scl_sync[1]) begin state<=ACK_HIGH; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                ACK_HIGH: if(sda_sync[1]) begin nack<=1; state<=STOP_LOW; end
                    else if(byte_index==2) state<=STOP_LOW;
                    else begin byte_index<=byte_index+1'b1; bit_index<=7; state<=BIT_LOW; end
                STOP_LOW: begin state<=STOP_RISE; wait_ticks<=0; end
                STOP_RISE: if(scl_sync[1]) begin state<=STOP_RELEASE; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                STOP_RELEASE: if(nack) state<=FAIL;
                    else if(index==30) state<=DONE;
                    else begin index<=index+1'b1; state<=START_WAIT; end
                DONE,FAIL: ;
                default: state<=FAIL;
            endcase
        end
    end
endmodule

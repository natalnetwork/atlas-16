// MIDI RX at nominal 31250 bps for 50 MHz sys clock (1600 clocks/bit).
// Receive-only 8N1 with start midpoint validation, stop checking,
// sync chain and one-byte mailbox. Unread byte retained on overrun.
module atlas_midi_rx #(parameter integer CLOCKS_PER_BIT=1600)(
    input logic clk,rst,rx,data_read,status_read,
    output logic [7:0] data,
    output logic ready,framing_error,overrun,event_pulse
);
    localparam integer SIZE=$clog2(CLOCKS_PER_BIT);
    typedef enum logic[1:0]{IDLE,START,DATA,STOP} state_t;
    state_t state;
    (* async_reg="true" *) logic rx1,rx2;
    logic [SIZE-1:0] count;
    logic [2:0] bit_index;
    logic [7:0] shift;
    always_ff @(posedge clk)begin
        if(rst)begin rx1<=1;rx2<=1;end
        else begin rx1<=rx;rx2<=rx1;end
    end
    always_ff @(posedge clk)begin
        if(rst)begin state<=IDLE;count<=0;bit_index<=0;shift<=0;data<=0;
            ready<=0;framing_error<=0;overrun<=0;event_pulse<=0;end
        else begin
            event_pulse<=0;
            if(data_read)ready<=0;
            if(status_read)begin framing_error<=0;overrun<=0;end
            case(state)
                IDLE:if(!rx2)begin count<=SIZE'(CLOCKS_PER_BIT/2-1);state<=START;end
                START:if(count==0)begin
                    if(!rx2)begin count<=SIZE'(CLOCKS_PER_BIT-1);bit_index<=0;state<=DATA;end
                    else state<=IDLE;
                end else count<=count-1'b1;
                DATA:if(count==0)begin
                    shift[bit_index]<=rx2;count<=SIZE'(CLOCKS_PER_BIT-1);
                    if(bit_index==7)state<=STOP;else bit_index<=bit_index+3'd1;
                end else count<=count-1'b1;
                STOP:if(count==0)begin
                    if(rx2)begin
                        if(!ready||data_read)begin data<=shift;ready<=1;end
                        else overrun<=1;
                    end else framing_error<=1;
                    event_pulse<=1;state<=IDLE;
                end else count<=count-1'b1;
                default:state<=IDLE;
            endcase
        end
    end
endmodule

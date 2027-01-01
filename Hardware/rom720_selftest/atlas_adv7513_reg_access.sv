// Open-drain, bounded, single ADV7513 Main Map transaction. 0x72/0x73.
// A read uses repeated START, then one byte and master NACK. Bus must
// be exclusively owned; no other master is allowed in the standalone ROM.
module atlas_adv7513_reg_access #(parameter integer HALF_PERIOD=250,WAIT_TICKS=4000)(
 input logic clk,rst,scl_in,sda_in,start,read_reg,
 input logic [7:0] address,write_data,
 output logic scl_low,sda_low,busy,done,error,
 output logic [7:0] read_data
);
 typedef enum logic [4:0] {IDLE,WAIT_BUS,START_HOLD,TX_LOW,TX_RISE,TX_HIGH,
   ACK_LOW,ACK_RISE,ACK_HIGH,RESTART_LOW,RESTART_RISE,RESTART_HOLD,
   RX_LOW,RX_RISE,RX_HIGH,NACK_LOW,NACK_RISE,NACK_HIGH,
   STOP_LOW,STOP_RISE,STOP_RELEASE,FAIL} state_t;
 state_t state;
 logic [15:0] divider,wait_ticks;
 logic [7:0] addr_latched,data_latched,rx,tx;
 logic reading,nacked;
 logic [1:0] byte_index;
 logic [2:0] bit_index;
 (* async_reg="true" *) logic [1:0] scl_sync,sda_sync;
 wire tick=divider==HALF_PERIOD-1;
 assign busy=state!=IDLE;
 always_comb begin
   case(byte_index)
    0:tx=8'h72;1:tx=addr_latched;2:tx=reading?8'h73:data_latched;default:tx=0;
   endcase
   scl_low=0;sda_low=0;
   if(!rst)case(state)
    START_HOLD,RESTART_HOLD:sda_low=1;
    TX_LOW:begin scl_low=1;sda_low=~tx[bit_index];end
    TX_RISE,TX_HIGH:sda_low=~tx[bit_index];
    ACK_LOW,RESTART_LOW,RX_LOW,NACK_LOW:scl_low=1;
    STOP_LOW:begin scl_low=1;sda_low=1;end
    STOP_RISE:sda_low=1;
    default:;
   endcase
 end
 always_ff @(posedge clk)begin
   if(rst)begin state<=IDLE;divider<=0;wait_ticks<=0;scl_sync<=0;sda_sync<=0;reading<=0;nacked<=0;
     addr_latched<=0;data_latched<=0;rx<=0;read_data<=0;byte_index<=0;bit_index<=7;done<=0;error<=0;end
   else begin
     scl_sync<={scl_sync[0],scl_in};sda_sync<={sda_sync[0],sda_in};done<=0;
     divider<=tick?16'd0:divider+1'b1;
     if(state==IDLE&&start)begin reading<=read_reg;addr_latched<=address;data_latched<=write_data;
       byte_index<=0;bit_index<=7;wait_ticks<=0;nacked<=0;error<=0;rx<=0;state<=WAIT_BUS;divider<=0;end
     else if(tick)case(state)
       WAIT_BUS:if(scl_sync[1]&&sda_sync[1])begin state<=START_HOLD;wait_ticks<=0;end else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       START_HOLD:state<=TX_LOW;
       TX_LOW:begin state<=TX_RISE;wait_ticks<=0;end
       TX_RISE:if(scl_sync[1])state<=TX_HIGH;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       TX_HIGH:if(bit_index==0)state<=ACK_LOW;else begin bit_index<=bit_index-1'b1;state<=TX_LOW;end
       ACK_LOW:begin state<=ACK_RISE;wait_ticks<=0;end
       ACK_RISE:if(scl_sync[1])state<=ACK_HIGH;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       ACK_HIGH:if(sda_sync[1])begin nacked<=1;state<=STOP_LOW;end
         else if(byte_index==1&&reading)state<=RESTART_LOW;
         else if(byte_index==2&&reading)begin bit_index<=7;state<=RX_LOW;end
         else if(byte_index==2)state<=STOP_LOW;
         else begin byte_index<=byte_index+1'b1;bit_index<=7;state<=TX_LOW;end
       RESTART_LOW:begin state<=RESTART_RISE;wait_ticks<=0;end
       RESTART_RISE:if(scl_sync[1]&&sda_sync[1])state<=RESTART_HOLD;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       RESTART_HOLD:begin byte_index<=2;bit_index<=7;state<=TX_LOW;end
       RX_LOW:begin state<=RX_RISE;wait_ticks<=0;end
       RX_RISE:if(scl_sync[1])state<=RX_HIGH;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       RX_HIGH:begin rx[bit_index]<=sda_sync[1];if(bit_index==0)state<=NACK_LOW;else begin bit_index<=bit_index-1'b1;state<=RX_LOW;end end
       NACK_LOW:begin state<=NACK_RISE;wait_ticks<=0;end
       NACK_RISE:if(scl_sync[1])state<=NACK_HIGH;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       NACK_HIGH:state<=STOP_LOW;
       STOP_LOW:begin state<=STOP_RISE;wait_ticks<=0;end
       STOP_RISE:if(scl_sync[1])state<=STOP_RELEASE;else if(wait_ticks==WAIT_TICKS-1)state<=FAIL;else wait_ticks<=wait_ticks+1'b1;
       STOP_RELEASE:begin if(reading&&!nacked)read_data<=rx;error<=nacked;done<=1;state<=IDLE;end
       FAIL:begin error<=1;done<=1;state<=IDLE;end
       default:;
     endcase
   end
 end
endmodule

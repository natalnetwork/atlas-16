// Standalone cold-start policy, no HPD override and no external memory.
// Independent command transport. Start only while transport idle; command
// fields remain stable until done. Legacy configuration engine is held
// reset except in CONFIGURE; never overlaps a register-access command.
module atlas_adv7513_cold_policy #(
 parameter integer POWER_SETTLE_CYCLES=250000, POLL_CYCLES=5000000
)(
 input logic clk,rst,
 output logic access_start,access_read,
 output logic [7:0] access_address,access_write_data,
 input logic access_busy,access_done,access_error,
 input logic [7:0] access_read_data,
 output logic configure_enable,
 input logic configure_done,configure_error,
 output logic ready,failed,hpd_detected,sink_detected,powered,pll_locked
);
 typedef enum logic [3:0] {HPD_START,HPD_WAIT,POWER_START,POWER_WAIT,SETTLE,
    POWER_CHECK_START,POWER_CHECK_WAIT,CONFIGURE,VERIFY_POWER_START,VERIFY_POWER_WAIT,
    VERIFY_SINK_START,VERIFY_SINK_WAIT,VERIFY_PLL_START,VERIFY_PLL_WAIT,WAIT_POLL,RETRY} state_t;
 state_t state;
 logic [31:0] wait_count;
 logic configuration_good;
 assign configure_enable=!rst&&state==CONFIGURE;
 // A failed command is not stale readiness; retry only after interval.
 always_ff @(posedge clk)begin
   if(rst)begin
     state<=HPD_START;wait_count<=0;access_start<=0;access_read<=0;access_address<=0;access_write_data<=0;
     ready<=0;failed<=0;configuration_good<=0;hpd_detected<=0;sink_detected<=0;powered<=0;pll_locked<=0;
   end else begin
     access_start<=0;
     case(state)
       HPD_START:if(!access_busy)begin access_start<=1;access_read<=1;access_address<=8'h42;state<=HPD_WAIT;end
       HPD_WAIT:if(access_done)begin
          if(access_error)begin failed<=1;wait_count<=0;state<=RETRY;end
          else begin
            hpd_detected<=access_read_data[6];sink_detected<=access_read_data[5];
            if(access_read_data[6])state<=POWER_START;
            else begin failed<=0;wait_count<=0;state<=RETRY;end
          end
       end
       POWER_START:if(!access_busy)begin access_start<=1;access_read<=0;access_address<=8'h41;access_write_data<=8'h10;state<=POWER_WAIT;end
       POWER_WAIT:if(access_done)begin wait_count<=0;if(access_error)begin failed<=1;state<=RETRY;end else state<=SETTLE;end
       SETTLE:if(wait_count>=POWER_SETTLE_CYCLES-1)state<=POWER_CHECK_START;else wait_count<=wait_count+1'b1;
       POWER_CHECK_START:if(!access_busy)begin access_start<=1;access_read<=1;access_address<=8'h41;state<=POWER_CHECK_WAIT;end
       POWER_CHECK_WAIT:if(access_done)begin
         powered<=!access_error&&!access_read_data[6];
         if(access_error||access_read_data[6])begin failed<=1;wait_count<=0;state<=RETRY;end
         else state<=CONFIGURE;
       end
       CONFIGURE:if(configure_error)begin failed<=1;wait_count<=0;state<=RETRY;end
          else if(configure_done)begin configuration_good<=1;state<=VERIFY_POWER_START;end
       VERIFY_POWER_START:if(!access_busy)begin access_start<=1;access_read<=1;access_address<=8'h41;state<=VERIFY_POWER_WAIT;end
       VERIFY_POWER_WAIT:if(access_done)begin powered<=!access_error&&!access_read_data[6];
         if(access_error||access_read_data[6])begin ready<=0;failed<=1;wait_count<=0;state<=RETRY;end else state<=VERIFY_SINK_START;end
       VERIFY_SINK_START:if(!access_busy)begin access_start<=1;access_read<=1;access_address<=8'h42;state<=VERIFY_SINK_WAIT;end
       VERIFY_SINK_WAIT:if(access_done)begin
         hpd_detected<=!access_error&&access_read_data[6];sink_detected<=!access_error&&access_read_data[5];
         if(access_error||!access_read_data[6])begin ready<=0;failed<=access_error;wait_count<=0;state<=RETRY;end
         else if(!access_read_data[5])begin ready<=0;failed<=0;wait_count<=0;state<=WAIT_POLL;end
         else state<=VERIFY_PLL_START;
       end
       VERIFY_PLL_START:if(!access_busy)begin access_start<=1;access_read<=1;access_address<=8'h9e;state<=VERIFY_PLL_WAIT;end
       VERIFY_PLL_WAIT:if(access_done)begin
         pll_locked<=!access_error&&access_read_data[4];
         ready<=configuration_good&&powered&&hpd_detected&&sink_detected&&!access_error&&access_read_data[4];
         failed<=access_error;wait_count<=0;
         if(access_error)state<=RETRY;else state<=WAIT_POLL;
       end
       WAIT_POLL:if(wait_count>=POLL_CYCLES-1)state<=VERIFY_POWER_START;else wait_count<=wait_count+1'b1;
       RETRY:begin ready<=0;configuration_good<=0;powered<=0;pll_locked<=0;
         if(wait_count>=POLL_CYCLES-1)state<=HPD_START;else wait_count<=wait_count+1'b1;end
       default:begin ready<=0;failed<=1;wait_count<=0;state<=RETRY;end
     endcase
   end
 end
endmodule

`timescale 1ns/1ps
module tb_atlas_adv7513_cold_policy;
 reg clk=0,rst=1;always #10 clk=~clk;
 wire access_start,access_read;wire [7:0] access_address,access_write_data;
 reg access_busy=0,access_done=0,access_error=0;
 reg [7:0] access_read_data=0;wire configure_enable;
 reg configure_done=0,configure_error=0;
 wire ready,failed,hpd_detected,sink_detected,powered,pll_locked;
 atlas_adv7513_cold_policy #(.POWER_SETTLE_CYCLES(10),.POLL_CYCLES(20)) dut(.*);
 reg hpd=0,sense=0,lock=0,down=1,ignore_power=1,fail_transfer=0,fail_cfg=0;
 integer checks=0,reads=0,writes=0,configs=0,delay=0,config_age=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s at %t",msg,$time);else checks++;endtask
 always @(posedge clk)begin
   access_done<=0;access_error<=0;
   if(rst)begin access_busy<=0;configure_done<=0;configure_error<=0;config_age<=0;end
   else begin
     if(access_start)begin
       ck(!access_busy&&!configure_enable,"exclusive transport owner");
       access_busy<=1;delay<=2;
       if(access_read)begin
         reads++;case(access_address)
          8'h42:access_read_data<={1'b1,hpd,sense,5'b0};
          8'h41:access_read_data<={1'b0,down,6'b010000};
          8'h9e:access_read_data<={3'b0,lock,4'b0};
          default:$fatal(1,"unexpected read");endcase
       end else begin writes++;ck(access_address==8'h41&&access_write_data==8'h10&&hpd,"power only after actual sink HPD");
         if(!ignore_power)down<=0;
       end
     end else if(access_busy)begin if(delay==0)begin access_busy<=0;access_done<=1;access_error<=fail_transfer;end else delay<=delay-1;end
     if(!configure_enable)begin config_age<=0;configure_done<=0;configure_error<=0;end
     else if(config_age==0)begin ck(!down&&hpd&&!access_busy,"configure only after readback and no overlap");configs++;config_age<=1;end
     else if(config_age==6)begin configure_done<=!fail_cfg;configure_error<=fail_cfg;end
     else config_age<=config_age+1;
   end
 end
 task cycles(input integer n);repeat(n)@(negedge clk);endtask
 initial begin
   cycles(4);rst=0;cycles(100);ck(reads>=2&&writes==0&&configs==0&&!ready,"no sink, no power or configure");
   hpd=1;cycles(200);ck(writes>0&&configs==0&&failed&&!ready,"ignored power write fails closed");
   ignore_power=0;fail_cfg=1;cycles(150);ck(configs>0&&!ready&&failed,"configuration failure remains unready");
   fail_cfg=0;cycles(150);ck(configs>1&&!ready&&!sink_detected,"no sink termination, no ready");
   sense=1;cycles(100);ck(!ready&&!pll_locked,"PLL unlocked, no ready");
   lock=1;wait(ready);#1;ck(hpd_detected&&sink_detected&&powered&&pll_locked&&!failed,"verified power sink PLL");
   @(negedge clk);hpd=0;sense=0;lock=0;down=1;wait(!ready);cycles(100);ck(!hpd_detected&&!ready,"hot unplug invalidates readiness");
   hpd=1;sense=1;lock=1;wait(ready);#1;ck(configs>=3&&powered,"reconfigured after sink returns");
   @(negedge clk);fail_transfer=1;wait(!ready);#1;ck(failed,"I2C error invalidates ready");
   @(negedge clk);fail_transfer=0;wait(ready);#1;ck(!failed,"bounded retry recovers");
   @(negedge clk);rst=1;cycles(2);ck(!ready&&!configure_enable&&!access_start,"reset fail closed");
   $display("PASS cold-start policy %0d checks, %0d reads, %0d power writes, %0d config runs",checks,reads,writes,configs);$finish;
 end
 initial begin #2000000;$fatal(1,"timeout state=%d ready=%b",dut.state,ready);end
endmodule

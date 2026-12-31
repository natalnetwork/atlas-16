`timescale 1ns/1ps
module tb_atlas_fpga_continuity_guard;
 localparam integer N=8;
 logic clk=0;
 logic [N-1:0] hr=0,cr=0,ext=0,req=0;
 wire [N-1:0] hs,cs,joint,release_seen,request_low,armed,lost,valid;
 genvar g;
 generate for(g=0;g<N;g=g+1)begin:units
 atlas_fpga_continuity_guard u(
   .clock(clk),.host_reset_async(hr[g]),.cpu_reset_async(cr[g]),
   .external_loss_async(ext[g]),.arm_request(req[g]),
   .seen_host_reset(hs[g]),.seen_cpu_reset(cs[g]),.joint_reset_seen(joint[g]),
   .release_seen(release_seen[g]),.request_low_seen(request_low[g]),
   .armed(armed[g]),.sticky_loss(lost[g]),.valid(valid[g]));
 end endgenerate
 integer checks=0;
 task automatic check(input logic yes,input string why);
   begin checks=checks+1;if(yes!==1'b1)begin $display("FAIL %s t=%0t",why,$time);$fatal(1);end end
 endtask
 task automatic ticks(input integer n);
   repeat(n)begin #4 clk=1;#4 clk=0;#1;end
 endtask
 task automatic pulse(input integer k,input integer type_id);
   begin
      if(type_id==0)hr[k]=1;
      else if(type_id==1)cr[k]=1;
      else ext[k]=1;
      #0;check(!valid[k],"raw event immediately inhibits before sticky NBA");
      #1;check(!valid[k],"raw event immediately inhibits");
      #1;
      if(type_id==0)hr[k]=0;
      else if(type_id==1)cr[k]=0;
      else ext[k]=0;
      #1;
   end
 endtask
 initial begin
   #1;
   check(valid==0&&lost==0&&armed==0&&release_seen==0,"configuration power-up safe");
   // A purely sub-clock assertion before startup is not joint reset proof.
   cr[1]=1;#1;cr[1]=0;#1;ticks(3);
   check(!cs[1]&&!joint[1]&&!release_seen[1],"unobserved pre-release pulse is not authority");
   // Six units receive true overlap, unit 1 only host reset, unit 2
   // gets host and CPU resets separately (never overlapping).
   hr=8'b11111111;cr=8'b11111001;
   req[0]=1;req[5]=1; // stale requests held across startup
   ticks(5);
   check(joint==8'b11111001,"actual overlapping witnesses only");
   hr[2]=0;ticks(4);cr[2]=1;ticks(4);cr[2]=0;
   hr=0;ticks(3);
   check(!release_seen[0]&&!armed[0],"one domain still held reset");
   cr=0;ticks(6);
   check(hs==8'hff&&cs==8'b11111101,"separate reset witnesses captured");
   check(release_seen==8'b11111001,"only qualified joint reset releases");
   check(!release_seen[1]&&!release_seen[2],"missing or nonoverlap cannot release");
   check(!armed[0]&&!armed[5],"held early request never grants");
   // Post-release reset before arm, with no clock edge.
   pulse(3,1);check(lost[3]&&!armed[3],"pre-arm loss after release retained");
   req[3]=1;ticks(2);check(!armed[3]&&!valid[3],"pre-arm fault denies arm");
   req[0]=0;req[5]=0;ticks(3);
   check(request_low[0]&&request_low[5],"fresh low observed");
   req[0]=1;req[4]=1;req[5]=1;req[6]=1;req[7]=1;ticks(2);
   check(valid[0]&&valid[4]&&valid[5]&&valid[6]&&valid[7],"five explicitly armed valid units");
   check(!valid[1]&&!valid[2]&&!valid[3],"unqualified never valid");
   // Guardian clock intentionally stopped low; pulse shorter than a clock.
   pulse(0,0);check(lost[0]&&!valid[0],"host reset latched with stopped clock");
   pulse(4,1);check(lost[4]&&!valid[4],"CPU reset latched with stopped clock");
   pulse(5,2);check(lost[5]&&!valid[5],"external loss latched with stopped clock");
   check(valid[6]&&valid[7],"independent qualified units unchanged");
   ticks(5);req=0;ticks(2);req=8'hff;ticks(3);
   check(!valid[0]&&!valid[3]&&!valid[4]&&!valid[5],"loss never rearmed");
   check(lost[0]&&lost[3]&&lost[4]&&lost[5],"sticky loss survives service reset/requests");
   check(valid[6]&&valid[7],"extra arm attempt does not create reset");
   hr[6]=1;cr[7]=1;ext[7]=1;#1;
   check(!valid[6]&&!valid[7],"held invalid conditions inhibit");
   ticks(3);hr=0;cr=0;ext=0;ticks(8);
   check(valid==0,"entire faulted/unqualified set remains denied");
   check(lost==8'b11111001,"all qualified instances loss latched; unqualified untouched");
   $display("PASS %0d FPGA continuity guard checks",checks);
   $finish;
 end
endmodule

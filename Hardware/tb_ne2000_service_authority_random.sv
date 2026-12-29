`timescale 1ns/1ps
// Independent Python-generated pre/post edge state/outputs; no internals.
module tb_ne2000_service_authority_random;
logic clk=0,rst=1,external_fence=1,current_session_valid=0,grant_valid=0;
logic [63:0] provisioned_lifetime=0,current_session=0;
logic [63:0] grant_lifetime=0,grant_expected_lease=0,grant_session=0;
wire grant_ready,authority_fault,lease_exhausted,ingress_fence,service_authorized;
wire [63:0] boot_lifetime,lease_token,authorized_session,last_lease;
atlas_ne2000_service_authority #(.LEASE_LIMIT(64'd15)) dut(.*);
always #5 clk=~clk;
integer fd,rc,checks=0,cycles=0;
reg[4:0] inputs,expected_flags;
reg[63:0] expected_boot,expected_lease,expected_session,expected_last;
reg[1023:0] filename;
task verify;
  rc=$fscanf(fd,"%h %h %h %h %h\n",expected_flags,expected_boot,expected_lease,expected_session,expected_last);
  if(rc!=5)$fatal(1,"invalid expected trace cycle %0d",cycles);
  checks++;
  if({grant_ready,authority_fault,lease_exhausted,ingress_fence,service_authorized}!==expected_flags)
    $fatal(1,"flags cycle %0d expected %h observed %h",cycles,expected_flags,{grant_ready,authority_fault,lease_exhausted,ingress_fence,service_authorized});
  checks++;
  if({boot_lifetime,lease_token,authorized_session,last_lease}!=={expected_boot,expected_lease,expected_session,expected_last})
    $fatal(1,"identity cycle %0d expected %h/%h/%h/%h actual %h/%h/%h/%h",cycles,expected_boot,expected_lease,expected_session,expected_last,boot_lifetime,lease_token,authorized_session,last_lease);
endtask
initial begin
 if(!$value$plusargs("trace=%s",filename))$fatal(1,"trace required");
 fd=$fopen(filename,"r");if(!fd)$fatal(1,"cannot read trace");
 // Deterministic initialized first boot, then trace starts at negedge.
 provisioned_lifetime=64'h1111000000000001;
 @(posedge clk);#1;
 while(!$feof(fd))begin
   @(negedge clk);
   rc=$fscanf(fd,"%h %h %h %h %h %h\n",inputs,provisioned_lifetime,current_session,grant_lifetime,grant_expected_lease,grant_session);
   if(rc!=6)$fatal(1,"invalid input trace cycle %0d",cycles);
   {rst,external_fence,current_session_valid,grant_valid}=inputs[3:0];#1;
   verify();
   @(posedge clk);#1;verify();cycles++;
 end
 $display("PASS randomized managed authority trace %0d cycles, %0d exact observations",cycles,checks);$finish;
end
initial begin #10000000;$fatal(1,"watchdog");end
endmodule

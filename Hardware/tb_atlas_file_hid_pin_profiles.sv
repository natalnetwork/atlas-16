`timescale 1ns/1ps
// Compile-time profile selection only. This is not a loader/hash execution
// test and never opens a physical transport. The complete loader tests use
// exactly the selected image and its actual streamed SHA.
module tb_atlas_file_hid_pin_profiles;
 reg clk=0;always #5 clk=~clk;reg reset=1;
 atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000),.HID_BOOT_PROFILE(1)) hid(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000)) legacy45(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(1)) legacy50(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(0)) older(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(1),.HID_BOOT_PROFILE(1)) invalid50(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(0),.SYSTEM_CLOCK_HZ(45_000_000),.HID_BOOT_PROFILE(1)) invalid_older(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000),.HID_BOOT_PROFILE(2)) invalid_unknown(.clk(clk),.reset(reset),.board_ready(1'b1),.loader_lease(1'b1));
 initial begin
  repeat(3)@(posedge clk);@(negedge clk);reset=0;#1;
  if(hid.PINNED_SHA!==256'h7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43||!hid.lease_valid)$fatal(1,"native HID pin");
  if(legacy45.PINNED_SHA!==256'h32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9||!legacy45.lease_valid)$fatal(1,"pre-HID45 pin");
  if(legacy50.PINNED_SHA!==256'he9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7||!legacy50.lease_valid)$fatal(1,"pre-HID50 pin");
  if(older.PINNED_SHA!==256'h9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b||!older.lease_valid)$fatal(1,"older pin");
  if(invalid50.lease_valid!==0||invalid_older.lease_valid!==0||invalid_unknown.lease_valid!==0)$fatal(1,"unsupported HID boot profile lease");
  if(hid.loader.AUTHORITY_SHA!==hid.PINNED_SHA||legacy45.loader.AUTHORITY_SHA!==legacy45.PINNED_SHA)$fatal(1,"actual transport parameter binding");
  $display("PASS four separate exact profile pins and three invalid-profile lease denials; transport parameter binding only");$finish;
 end
endmodule

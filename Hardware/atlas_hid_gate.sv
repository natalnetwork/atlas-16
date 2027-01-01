// Source-only typed HPS HID ingress gate. No address mux or raw HPS
// mailbox passthrough. Destination must be exclusively connected to
// the existing guest keyboard and native packed mouse snapshot.
// A trusted boot/continuity authority supplies permit; no guest bit or
// caller-provided identity can create it. Permit loss clears all input.
module atlas_hid_gate(
 input logic clk,rst,permit,key_write,mouse_write,
 input logic [31:0] key_data,mouse_data,
 output logic [15:0] key,
 output logic [31:0] mouse_packed,
 output logic [13:0] mouse_sequence,
 output logic mouse_valid,rejected,ready
);
 wire key_ok=key_data[31:16]==0&&(key_data[15:0]==0||key_data[15:0]==9||
       (key_data[15:0]>=16'd32&&key_data[15:0]<=16'd126)||
       (key_data[15:0]>=16'd128&&key_data[15:0]<=16'd152));
 wire mouse_ok=mouse_data[31:24]==8'ha6&&mouse_data[9:0]<10'd854&&mouse_data[18:10]<9'd480&&
       (mouse_data[23]||mouse_data[22:19]==0);
 logic [15:0] stored_key;
 logic [31:0] stored_mouse;
 logic [13:0] stored_sequence;
 logic stored_valid;
 // On an authority failure, do not wait for another system clock to
 // withdraw externally visible HID data. A later permit requires a fresh
 // sampled reset/authority epoch; old state cannot reappear after loss.
 wire invalid=rst||!permit;
 (* async_reg="true" *) logic [2:0] permit_pipe=0;
 always_ff @(posedge clk or posedge invalid)begin
    if(invalid)permit_pipe<=0;else permit_pipe<={permit_pipe[1:0],1'b1};
 end
 wire hid_reset=!permit_pipe[2];
 assign ready=!invalid&&!hid_reset;
 assign key=(invalid||hid_reset)?16'd0:stored_key;
 assign mouse_packed=(invalid||hid_reset)?32'ha6000000:stored_mouse;
 assign mouse_valid=!invalid&&!hid_reset&&stored_valid;
 assign mouse_sequence=stored_sequence;
 always_ff @(posedge clk or posedge hid_reset)begin
    if(hid_reset)begin stored_key<=0;stored_mouse<=32'ha6000000;stored_sequence<=0;stored_valid<=0;rejected<=0;end
    else begin
       rejected<=0;
       if(key_write&&mouse_write)rejected<=1;
       else if(key_write)begin if(key_ok)stored_key<=key_data[15:0];else rejected<=1;end
       else if(mouse_write)begin
         if(mouse_ok)begin stored_mouse<=mouse_data;stored_valid<=mouse_data[23];stored_sequence<=stored_sequence+1'b1;end
         else rejected<=1;
       end
    end
 end
endmodule

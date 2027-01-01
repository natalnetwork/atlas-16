// Source-only deterministic guest HID projection. Default legacy path is
// identical to previous mailbox output. Typed mode ignores all legacy
// keyboard/mouse writes; only a verified external typed snapshot enters.
module atlas_hid_guest_mux #(parameter integer TYPED_HID=0)(
 input logic cpu_reset,
 input logic [15:0] legacy_key,legacy_x,legacy_y,legacy_buttons,legacy_meta,
 input logic [15:0] typed_key,
 input logic [31:0] typed_mouse_packed,
 input logic [13:0] typed_mouse_sequence,
 input logic typed_mouse_valid,
 output logic [15:0] key,x,y,buttons,meta
);
 generate if(TYPED_HID==1)begin:typed
   // A bad/disconnected mouse sample cannot assert buttons or position.
   // The upstream gate independently validates the complete packet.
   wire valid=!cpu_reset&&typed_mouse_valid&&typed_mouse_packed[31:24]==8'ha6&&typed_mouse_packed[23]&&
     typed_mouse_packed[9:0]<10'd854&&typed_mouse_packed[18:10]<9'd480;
   assign key=cpu_reset?16'd0:typed_key;
   assign x=valid?{6'b0,typed_mouse_packed[9:0]}:16'd0;
   assign y=valid?{7'b0,typed_mouse_packed[18:10]}:16'd0;
   assign buttons=valid?{1'b1,11'b0,typed_mouse_packed[22:19]}:16'd0;
   assign meta={1'b1,valid,typed_mouse_sequence};
 end else begin:legacy
   assign {key,x,y,buttons,meta}={legacy_key,legacy_x,legacy_y,legacy_buttons,legacy_meta};
 end endgenerate
endmodule

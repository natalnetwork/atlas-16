// Source-only trusted board composition guard, same SYSTEM clock as the
// native CPU and both HPS file windows. None of the trusted_* inputs
// are written by these LW windows or by Hack+ guest memory. Their actual
// administrator-authenticated durable source is still a board requirement.
// The ROM pin is fixed to the separately tested native DOS2aa image.
module atlas_file_board_authority #(parameter integer DOCUMENT_PROFILE=0)(
 input logic clk,reset,board_ready,loader_lease,transport_hold,
 input logic [3:0] phase,
 input logic verified_pin_match,
 input logic [4:0] load_cmd,
 input logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
 input logic selector_fault,irq_fault,overlay_trap,
 input logic [16:0] written_words,verified_words,
 input logic [3:0] published_pages,
 input logic trusted_manager_request,trusted_owner_request,trusted_owner_recovered,
 input logic [63:0] trusted_owner_boot,trusted_owner_lease,
 input logic [15:0] trusted_owner_id,
 input logic afsb_quiescent,afge_quiescent,
 // Only document profile enables these independently observed HPS
 // clock drain inputs. Prior profile remains exactly two-port.
 input logic adw_h_quiescent,adw_c_quiescent_host,document_quiescent,document_code_fault,
 output wire core_hold,rom_trusted,management_access,owner_enabled,owner_recovered,
 output logic [63:0] owner_boot,owner_lease,
 output logic [15:0] owner_id
);
 localparam logic [3:0] COMMITTED=4,RUNNING=5;
 // The loader registers equality to the fixed ROM identity at the
 // exact edge at which the actual readback hash is published. Reset
 // and every digest-clear edge clear the witness together. Keep all
 // dynamic fault/lease/store checks combinational for immediate revoke.
 wire profile_valid=DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1;
 wire exact_image=!reset&&board_ready&&profile_valid&&loader_lease&&
     (phase==COMMITTED||phase==RUNNING)&&verified_pin_match&&
     image_ready&&!load_active&&!verify_pending&&!loader_fault&&
     !selector_fault&&!irq_fault&&!overlay_trap&&load_cmd==0&&
     written_words==17'd90112&&verified_words==17'd90112&&published_pages==4'd8;
 logic pin_qualified;
 always_ff @(posedge clk)begin
    if(!exact_image)pin_qualified<=0;
    else if(phase==COMMITTED&&transport_hold&&cpu_blocked)pin_qualified<=1;
 end
 assign rom_trusted=pin_qualified&&exact_image;
 // Native top sees trust go high while still held. RUN reply acceptance
 // must subsequently actually move ATO2 into RUNNING and release hold.
 assign core_hold=!(rom_trusted&&phase==RUNNING&&!transport_hold);
 wire both_drained=afsb_quiescent&&afge_quiescent&&
      (DOCUMENT_PROFILE==0||(DOCUMENT_PROFILE==1&&adw_h_quiescent&&adw_c_quiescent_host&&document_quiescent));
 logic manager_armed,manager_live;
 always_ff @(posedge clk)begin
    if(reset||!board_ready||!profile_valid)begin manager_armed<=0;manager_live<=0;end
    else if(!trusted_manager_request)begin manager_armed<=1;manager_live<=0;end
    else if(manager_armed)begin
        // Consume even a denied edge; late drain cannot resurrect it.
        manager_armed<=0;manager_live<=both_drained;
    end
 end
 // Management/drain status must remain accessible independently of
 // whether a native file owner is active. Actual manager withdrawal is
 // immediate; both original transport blocks then stop and drain.
 assign management_access=!reset&&board_ready&&profile_valid&&manager_live&&trusted_manager_request;
 logic owner_armed,owner_latched;
 logic [63:0] last_boot,last_lease;
 wire valid_run=rom_trusted&&!core_hold&&!cpu_blocked&&(DOCUMENT_PROFILE==0||!document_code_fault);
 // Equality is intentionally a separate, balanced combinational
 // reduction, not a shared result of the wide high-water ordering
 // comparator. Preserve the 24 six-bit equality nodes through Quartus
 // synthesis. Every owner bit is still observed before the next edge;
 // loss of identity continues to revoke immediately.
 wire [143:0] requested_identity={trusted_owner_boot,trusted_owner_lease,trusted_owner_id};
 wire [143:0] observed_identity={owner_boot,owner_lease,owner_id};
 wire [23:0] owner_match_groups /* synthesis keep */;
 genvar group_index;
 generate for(group_index=0;group_index<24;group_index=group_index+1)begin:owner_compare
    assign owner_match_groups[group_index]=
        requested_identity[6*group_index+:6]==observed_identity[6*group_index+:6];
 end endgenerate
 wire fields_equal /* synthesis keep */;
 assign fields_equal=&owner_match_groups;
 wire next_identity=trusted_owner_boot!=0&&trusted_owner_lease!=0&&trusted_owner_id!=0&&
     (trusted_owner_boot>last_boot||(trusted_owner_boot==last_boot&&trusted_owner_lease>last_lease));
 assign owner_enabled=!reset&&management_access&&valid_run&&owner_latched&&trusted_owner_request&&trusted_owner_recovered&&fields_equal;
 assign owner_recovered=owner_enabled&&trusted_owner_recovered;
 always_ff @(posedge clk)begin
    if(reset)begin
        owner_armed<=0;owner_latched<=0;last_boot<=0;last_lease<=0;
        owner_boot<=0;owner_lease<=0;owner_id<=0;
    end else if(!management_access||!valid_run)begin owner_armed<=0;owner_latched<=0;end
    else if(!trusted_owner_request)begin owner_armed<=1;owner_latched<=0;end
    else if(owner_latched)begin
        if(!trusted_owner_recovered||!fields_equal)begin owner_armed<=0;owner_latched<=0;end
    end else if(owner_armed)begin
        owner_armed<=0;
        if(both_drained&&trusted_owner_recovered&&next_identity)begin
            owner_boot<=trusted_owner_boot;owner_lease<=trusted_owner_lease;owner_id<=trusted_owner_id;
            last_boot<=trusted_owner_boot;last_lease<=trusted_owner_lease;owner_latched<=1;
        end
    end
 end
 // The high water mark above is volatile. Real post-reset durability
 // must come from the trusted journal/boot authority, never this counter.
endmodule

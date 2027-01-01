// MIT — AFSM v1, a typed supervisor for a *dedicated privileged HPS*
// transport. No authorization from the guest or the two file windows.
// The actual host driver and generated physical isolation are not
// supplied by this logical module. Durable recovery is a trusted host
// responsibility, not proven by a staged number or a command.
module atlas_file_supervisor_mmio #(
 parameter integer HEARTBEAT_TICKS=250000000,DOCUMENT_PROFILE=0,DOCUMENT_LIFETIME=0,DOCUMENT_CONTINUITY=0,DOCUMENT_HID=0
)(
 input logic clk,reset,board_ready,
 input logic overlay_session_ready,overlay_target_lease_valid,overlay_device_drained,
 input logic rom_trusted,core_hold,management_access,owner_enabled,
 input logic [3:0] loader_phase,
 input logic afsb_quiescent,afge_quiescent,native_owner_live,native_grant_active,native_armed,
 input logic adw_h_quiescent,adw_c_quiescent_host,document_quiescent,document_code_fault,
 input logic adw_h_nonce_fresh,adw_c_nonce_fresh_host,document_reset_fresh,
 // V4 only: actual observed native service and CPU reset, board loss,
 // and the real admin conduit reset. No reset of the guard itself.
 input logic continuity_host_reset,continuity_cpu_reset,continuity_external_loss,continuity_bus_reset,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [4:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,
 output wire overlay_lease_request,trusted_manager_request,trusted_owner_request,trusted_owner_recovered,
 output logic [63:0] trusted_owner_boot,trusted_owner_lease,
 output logic [15:0] trusted_owner_id,
 // V5 only, explicit typed input outputs; legacy profiles are neutral.
 output wire [15:0] hid_key,
 output wire [31:0] hid_mouse_packed,
 output wire [13:0] hid_mouse_sequence,
 output wire hid_mouse_valid
);
 localparam [7:0] CLAIM_LOADER=1,HEARTBEAT=2,START_MANAGER=3,START_OWNER=4,
                   STOP_OWNER=5,STOP_MANAGER=6,STOP_ALL=7;
 localparam [2:0] ACCEPTED=1,DENIED=2,MALFORMED=3,LOST=4;
 localparam integer TIMER_BITS=$clog2(HEARTBEAT_TICKS+1);
 logic armed,sticky_fault,closed,loader_request,manager_request,owner_request;
 logic lease_seen,run_seen;
 logic [TIMER_BITS-1:0] timer;
 logic [1:0] manager_pending,owner_pending;
 logic [23:0] next_sequence,last_sequence;
 logic [2:0] result;
 logic [4:0] staged;
 logic [63:0] stage_boot,stage_lease,last_boot,last_lease;
 logic [31:0] stage_id;
 wire profile_valid=(DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1)&&
     (DOCUMENT_LIFETIME==0||(DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1))&&
     (DOCUMENT_CONTINUITY==0||(DOCUMENT_CONTINUITY==1&&DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1))&&
     (DOCUMENT_HID==0||(DOCUMENT_HID==1&&DOCUMENT_CONTINUITY==1&&DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1));
 wire continuity_valid,continuity_loss,continuity_diag;
 wire [31:0] continuity_status;
 wire awake=!reset&&board_ready&&profile_valid&&armed&&!sticky_fault&&!closed&&!continuity_loss;
 // Do not feed lease_valid or rom_trusted combinationally back into
 // their own generating request. Existing board guard independently
 // withdraws actual permissions; loss is latched at the next clock here.
 assign overlay_lease_request=awake&&overlay_session_ready&&loader_request;
 assign trusted_manager_request=overlay_lease_request&&manager_request&&continuity_valid;
 assign trusted_owner_request=trusted_manager_request&&owner_request;
 assign trusted_owner_recovered=trusted_owner_request;
 wire valid_run=overlay_target_lease_valid&&rom_trusted&&!core_hold&&loader_phase==5;
 wire both_drained=afsb_quiescent&&afge_quiescent&&
     (DOCUMENT_PROFILE==0||(DOCUMENT_PROFILE==1&&adw_h_quiescent&&adw_c_quiescent_host&&document_quiescent));
 wire native_idle=!native_owner_live&&!native_grant_active&&!native_armed;
 // Diagnostic, not an admission token: request must be withdrawn and
 // independent authority, native owner, grant and armed status idle.
 wire owner_withdrawn=native_idle&&!owner_enabled&&!owner_request&&(owner_pending==0);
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
 wire owner_matches /* synthesis keep */;
 assign owner_matches=&owner_match_groups;
 wire next_identity=stage_boot!=0&&stage_lease!=0&&stage_id!=0&&stage_id[31:16]==0&&
     (stage_boot>last_boot||(stage_boot==last_boot&&stage_lease>last_lease));
 wire bus_active=avs_read||avs_write;
 // A configured v4 guard never makes service-reset status itself stall.
 // This does NOT make MMIO safe when the Qsys bus/bridge/clock is down.
 assign avs_waitrequest=(continuity_diag||continuity_loss)?continuity_bus_reset:(reset||!board_ready||!armed||!profile_valid);
 wire raw_bus_accept=bus_active&&!avs_waitrequest&&!continuity_diag&&!continuity_loss;
 wire hid_select=DOCUMENT_HID==1&&avs_address>=23;
 wire bus_accept=raw_bus_accept&&!hid_select;
 wire [31:0] hid_rdata;
 generate if(DOCUMENT_HID==1&&DOCUMENT_CONTINUITY==1&&DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1)begin:typed_hid
    // Loader/board/continuity authority only; independent of file owner.
    wire hid_permit=overlay_lease_request&&continuity_valid&&valid_run&&!document_code_fault;
    atlas_hid_mmio hid(.clk(clk),.rst(reset),.permit(hid_permit),.accept(raw_bus_accept&&hid_select),
      .read_en(avs_read),.write_en(avs_write),.address(avs_address),.byteenable(avs_byteenable),.wdata(avs_writedata),.rdata(hid_rdata),
      .key(hid_key),.mouse_packed(hid_mouse_packed),.mouse_sequence(hid_mouse_sequence),.mouse_valid(hid_mouse_valid));
 end else begin:no_hid
    assign hid_rdata=0;assign hid_key=0;assign hid_mouse_packed=32'ha6000000;assign hid_mouse_sequence=0;assign hid_mouse_valid=0;
 end endgenerate
 wire malformed_access=avs_byteenable!=4'hf||(avs_read&&avs_write);
 wire [23:0] command_sequence=avs_writedata[31:8];
 wire [7:0] opcode=avs_writedata[7:0];
 generate if(DOCUMENT_CONTINUITY==1&&DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1)begin:config_lifetime
    wire seen_host,seen_cpu,joint_seen,release_seen,request_low_seen,guard_armed;
    wire raw_invalid=continuity_host_reset||continuity_cpu_reset||continuity_external_loss;
    logic arm_write_previous=0,arm_idle_seen=0;
    wire arm_write=avs_write&&avs_address==22;
    wire arm_ready=release_seen&&request_low_seen&&arm_idle_seen&&!guard_armed&&!continuity_loss&&!raw_invalid&&
        !continuity_bus_reset&&awake&&valid_run&&both_drained&&native_idle&&!owner_enabled&&!management_access&&
        !manager_request&&!owner_request&&!document_code_fault&&adw_h_nonce_fresh&&adw_c_nonce_fresh_host&&document_reset_fresh;
    wire arm_request=arm_write&&!arm_write_previous&&!avs_read&&avs_byteenable==4'hf&&avs_writedata==32'h344d5241&&arm_ready;
    // Track the raw write (including denied writes), so a held/stale
    // write cannot become a fresh arm simply because readiness changes.
    always_ff @(posedge clk)begin
        arm_write_previous<=arm_write;
        if(release_seen&&!raw_invalid&&!continuity_bus_reset&&!bus_active)arm_idle_seen<=1;
    end
    atlas_fpga_continuity_guard guard(
        .clock(clk),.host_reset_async(continuity_host_reset),.cpu_reset_async(continuity_cpu_reset),
        .external_loss_async(continuity_external_loss),.arm_request(arm_request),
        .seen_host_reset(seen_host),.seen_cpu_reset(seen_cpu),.joint_reset_seen(joint_seen),
        .release_seen(release_seen),.request_low_seen(request_low_seen),.armed(guard_armed),
        .sticky_loss(continuity_loss),.valid(continuity_valid));
    assign continuity_diag=avs_address>=20&&avs_address<=22;
    assign continuity_status={21'b0,raw_invalid,arm_ready,arm_idle_seen,continuity_valid,continuity_loss,
        guard_armed,request_low_seen,release_seen,joint_seen,seen_cpu,seen_host};
 end else begin:legacy_lifetime
    // AFSM v1–3 reserved behaviour and authority paths stay unchanged.
    assign continuity_valid=1;assign continuity_loss=0;assign continuity_diag=0;assign continuity_status=0;
 end endgenerate
 wire [31:0] status={13'b0,(manager_pending!=0||owner_pending!=0),armed,owner_request,
     manager_request,loader_request,sticky_fault,native_armed,native_grant_active,native_owner_live,
     afge_quiescent,afsb_quiescent,owner_enabled,management_access,core_hold,rom_trusted,
     overlay_device_drained,overlay_target_lease_valid,overlay_session_ready,board_ready};
 always @* begin
    avs_readdata=0;
    if((continuity_diag||continuity_loss)&&!continuity_bus_reset&&avs_read&&!malformed_access)begin
       case(avs_address)
           0:avs_readdata=32'h4d534641;
           1:avs_readdata=DOCUMENT_HID==1?32'd5:32'd4;
           10:if(continuity_loss)avs_readdata={29'b0,LOST};
           20:avs_readdata=32'h34474643;
           21:avs_readdata=continuity_status;
           default:avs_readdata=0;
       endcase
    end else if(raw_bus_accept&&hid_select)begin
       avs_readdata=hid_rdata;
    end else if(bus_accept&&avs_read&&!malformed_access)begin
       case(avs_address)
           0:avs_readdata=32'h4d534641;
           1:avs_readdata=DOCUMENT_HID==1?32'd5:(DOCUMENT_CONTINUITY==1?32'd4:(DOCUMENT_LIFETIME==1?32'd3:(DOCUMENT_PROFILE==1?32'd2:32'd1)));
           2:avs_readdata=status;
           3:avs_readdata={8'b0,next_sequence};
           10:avs_readdata={29'b0,result};
           11:avs_readdata={8'b0,last_sequence};
           12:avs_readdata=owner_boot[31:0];
           13:avs_readdata=owner_boot[63:32];
           14:avs_readdata=owner_lease[31:0];
           15:avs_readdata=owner_lease[63:32];
           16:avs_readdata={16'b0,owner_id};
           17:avs_readdata={28'b0,loader_phase};
           // v2 explicitly reports actual independent third-port
           // drains and code fault. V1 reserved read stays zero.
           18:if(DOCUMENT_PROFILE==1)avs_readdata={28'b0,document_code_fault,document_quiescent,adw_c_quiescent_host,adw_h_quiescent};
           // V3 only: raw hardware observations from the document service.
           // V1/V2 reserved read remains zero. Not a durable reset epoch.
           19:if(DOCUMENT_LIFETIME==1)avs_readdata={28'b0,owner_withdrawn,document_reset_fresh,adw_c_nonce_fresh_host,adw_h_nonce_fresh};
           default:avs_readdata=0;
       endcase
    end
 end
 task automatic stop_owner;
   begin owner_request<=0;owner_pending<=0;end
 endtask
 task automatic stop_manager;
   begin manager_request<=0;manager_pending<=0;stop_owner();end
 endtask
 task automatic stop_all;
   begin loader_request<=0;timer<=0;stop_manager();end
 endtask
 task automatic fault(input [2:0] reason);
   begin sticky_fault<=1;result<=reason;staged<=0;stop_all();end
 endtask
 always_ff @(posedge clk)begin
    if(reset)begin
       armed<=0;sticky_fault<=0;closed<=0;loader_request<=0;manager_request<=0;owner_request<=0;
       lease_seen<=0;run_seen<=0;timer<=0;manager_pending<=0;owner_pending<=0;
       next_sequence<=1;last_sequence<=0;result<=0;staged<=0;
       stage_boot<=0;stage_lease<=0;stage_id<=0;last_boot<=0;last_lease<=0;
       trusted_owner_boot<=0;trusted_owner_lease<=0;trusted_owner_id<=0;
    end else if(continuity_loss)begin
       fault(LOST);
    end else if(!board_ready)begin
       if(armed)fault(LOST);
    end else if(!armed)begin
       if(!bus_active)armed<=1;
    end else if(!sticky_fault)begin
       if(loader_request&&(timer<=1||!overlay_session_ready||
          (lease_seen&&!overlay_target_lease_valid)||(run_seen&&!valid_run)))begin
           fault(LOST);
       end else begin
          if(loader_request)begin
             timer<=timer-1'b1;
             if(overlay_target_lease_valid)lease_seen<=1;
             if(valid_run)run_seen<=1;
          end
          if(manager_pending!=0)manager_pending<=manager_pending-1'b1;
          if(owner_pending!=0)owner_pending<=owner_pending-1'b1;
          // Two clocks allow the actual authority to consume a new edge.
          // Any later loss is sticky at this request level, never rearmed
          // automatically. A fresh explicit command is required.
          if(manager_request&&manager_pending<=1&&!management_access)begin
             stop_manager();staged<=0;
          end
          if(owner_request&&owner_pending<=1&&(!owner_enabled||!owner_matches))
             stop_owner();
          if(bus_accept)begin
             if(malformed_access)fault(MALFORMED);
             else if(avs_write)begin
                if(avs_address>=4&&avs_address<=8)begin
                   if(!closed&&manager_request&&management_access&&!owner_request&&manager_pending==0)begin
                      staged[avs_address-4]<=1;
                      case(avs_address)
                          4:stage_boot[31:0]<=avs_writedata;
                          5:stage_boot[63:32]<=avs_writedata;
                          6:stage_lease[31:0]<=avs_writedata;
                          7:stage_lease[63:32]<=avs_writedata;
                          8:stage_id<=avs_writedata;
                          default:begin end
                      endcase
                   end else fault(MALFORMED);
                end else if(avs_address==9)begin
                   if(command_sequence!=next_sequence||next_sequence==24'hffffff||
                      opcode<CLAIM_LOADER||opcode>STOP_ALL)fault(MALFORMED);
                   else begin
                      last_sequence<=next_sequence;next_sequence<=next_sequence+1'b1;
                      staged<=0;result<=DENIED;
                      if(!closed)case(opcode)
                         CLAIM_LOADER:if(!loader_request&&overlay_session_ready&&overlay_device_drained&&
                            !overlay_target_lease_valid&&core_hold&&loader_phase==0)begin
                              loader_request<=1;timer<=TIMER_BITS'(HEARTBEAT_TICKS);result<=ACCEPTED;
                         end
                         HEARTBEAT:if(loader_request)begin timer<=TIMER_BITS'(HEARTBEAT_TICKS);result<=ACCEPTED;end
                         START_MANAGER:if(continuity_valid&&loader_request&&valid_run&&both_drained&&!manager_request&&
                           !management_access&&!owner_enabled&&native_idle)begin
                              manager_request<=1;manager_pending<=2;result<=ACCEPTED;
                         end
                         START_OWNER:if(continuity_valid&&manager_request&&management_access&&manager_pending==0&&valid_run&&both_drained&&
                           native_idle&&!owner_request&&!owner_enabled&&
                           (DOCUMENT_PROFILE==0||!document_code_fault)&&staged==5'b11111&&next_identity)begin
                              trusted_owner_boot<=stage_boot;trusted_owner_lease<=stage_lease;trusted_owner_id<=stage_id[15:0];
                              last_boot<=stage_boot;last_lease<=stage_lease;owner_request<=1;owner_pending<=2;result<=ACCEPTED;
                         end
                         STOP_OWNER:begin stop_owner();result<=ACCEPTED;end
                         STOP_MANAGER:begin stop_manager();result<=ACCEPTED;end
                         STOP_ALL:begin stop_all();closed<=1;result<=ACCEPTED;end
                         default:begin end
                      endcase
                   end
                end else fault(MALFORMED);
             end
          end
       end
    end
 end
endmodule

// DOS2ad, source-only fixed-ROM native file scope witness. This mirrors
// only actual retired writes to small CPU-local kernel words. The exact
// authenticated ROM profile, trusted ROM qualifier, exclusive CPU-local
// RAM ownership, and expected HPS owner must be established externally.
// Never use this for arbitrary machine-code ROMs or guest-provided flags.
module atlas_file_native_scope #(
 parameter integer ECHO_BEGIN_PC=0,ECHO_END_PC=0,Y_ECHO_BEGIN_PC=0,Y_ECHO_END_PC=0,PENDING_PC=0
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,irq_context,
 input logic cpu_retire,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,expected_owner,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 output wire native_owner_valid,owner_live,service_active,echo_scope,pending_scope,
 output wire [15:0] native_owner
);
 // These private addresses are explicitly pinned by the DOS2aa ROM.
 // A guest ATX3 heap cannot write these kernel words.
 logic [15:0] phase,grant,auth_owner,active_owner,high_owner,auth_mode,app_mode,overlap;
 logic [15:0] gate,evt,mark,role,job,txn,arm,result,saved_page;
 wire trusted=rom_trusted&&hack_plus&&!cpu_rst&&!reset;
 always_ff @(posedge clk)begin
  if(!trusted)begin
   phase<=0;grant<=0;auth_owner<=0;active_owner<=0;high_owner<=0;auth_mode<=0;app_mode<=0;overlap<=0;
   gate<=0;evt<=0;mark<=0;role<=0;job<=0;txn<=0;arm<=0;result<=0;saved_page<=0;
  end else if(cpu_retire&&cpu_mem_write&&!bank_owned)begin
   case(cpu_addr)
    16'd3521:phase<=cpu_wdata;
    16'd3254:grant<=cpu_wdata;
    16'd3527:auth_owner<=cpu_wdata;
    16'd3610:active_owner<=cpu_wdata;
    16'd3611:high_owner<=cpu_wdata;
    16'd3529:auth_mode<=cpu_wdata;
    16'd2805:app_mode<=cpu_wdata;
    16'd9926:overlap<=cpu_wdata;
    16'd3526:gate<=cpu_wdata;
    16'd3525:evt<=cpu_wdata;
    16'd3640:mark<=cpu_wdata;
    16'd3653:role<=cpu_wdata;
    16'd3654:job<=cpu_wdata;
    16'd3659:txn<=cpu_wdata;
    16'd3616:arm<=cpu_wdata;
    16'd3617:result<=cpu_wdata;
    16'd3524:saved_page<=cpu_wdata;
    default:begin end
   endcase
  end
 end
 assign native_owner_valid=trusted&&phase==2&&grant==1&&auth_owner!=0&&
  auth_owner==active_owner&&active_owner==high_owner&&auth_mode==app_mode&&
  (app_mode==1||app_mode==2)&&overlap==0;
 assign native_owner=native_owner_valid?active_owner:16'd0;
 assign owner_live=native_owner_valid&&expected_owner!=0&&active_owner==expected_owner;
 wire authorized=owner_live&&!irq_context;
 assign service_active=authorized&&gate==6&&evt==12&&selected_page==5&&cpu_pc>=15'd24576;
 wire initial_offer=txn==0&&(role==2||role==5)&&evt==17&&
  ECHO_END_PC>ECHO_BEGIN_PC&&cpu_pc>=ECHO_BEGIN_PC&&cpu_pc<ECHO_END_PC;
 wire continued_offer=txn==1&&((evt==18&&(role==5||role==6))||(evt==21&&role==6))&&
  Y_ECHO_END_PC>Y_ECHO_BEGIN_PC&&cpu_pc>=Y_ECHO_BEGIN_PC&&cpu_pc<Y_ECHO_END_PC;
 assign echo_scope=authorized&&selected_page==7&&gate==9&&mark==3&&job==1&&(initial_offer||continued_offer);
 assign pending_scope=authorized&&gate==6&&evt==12&&arm==1&&result==4&&saved_page=={13'd0,selected_page}&&
  PENDING_PC!=0&&cpu_pc==PENDING_PC;
endmodule

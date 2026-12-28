// MIT — local trusted administrative endpoint. Not a physical HPS adapter.
// A separate transport must deliver NIC-clock commands and peer-reset evidence.
module atlas_ne2000_supervisor(
 input logic clk,rst,loss,peer_reset_confirmed,
 input logic cmd_valid,
 output logic cmd_ready,
 input logic [63:0] cmd_epoch,cmd_id,cmd_arg,
 input logic [2:0] cmd_op,
 output logic rsp_valid,
 input logic rsp_ready,
 output logic [63:0] rsp_epoch,rsp_id,rsp_arg,rsp_next_epoch,
 output logic [2:0] rsp_op,
 output logic [1:0] rsp_result,
 output logic [7:0] rsp_status,
 output logic [63:0] rsp_session,rsp_ticket,
 output logic [63:0] epoch,
 output logic exhausted,stop,quiesce,transport_reset,peer_proof,
 output logic open_valid,host_abort_valid,
 output logic [63:0] open_session,host_abort_ticket,
 input logic stopped,drained,active,host_pending,open_ready,host_abort_ready,
 input logic [63:0] active_session,host_ticket,
 input logic open_accepted,host_abort_accepted
);
 localparam [2:0] STATUS=0,STOP=1,REVOKE=2,RESET=3,ABORT=4,OPEN=5,RUN=6;
 localparam [1:0] OK=0,REFUSED=1,STALE=2;
 logic stop_q,revoke_q,reset_q,loss_q,proof_armed,offer_armed,reply_q;
 logic [63:0] high_water;
 wire lost_edge=loss&&!loss_q;
 wire epoch_full=&epoch;
 assign rsp_valid=reply_q&&!rst;
 assign cmd_ready=!rst&&!loss&&!exhausted&&!reply_q&&offer_armed&&!revoke_q&&!reset_q;
 wire take=cmd_valid&&cmd_ready;
 wire fresh=cmd_epoch==epoch&&cmd_id>high_water;
 wire execute=take&&fresh;
 // Only loss has an immediate combinational path. Normal revoke/reset
 // launch from registered pulses, avoiding feedback through active/drain.
 assign stop=rst||loss||exhausted||stop_q;
 assign quiesce=revoke_q&&!rst;
 assign transport_reset=(loss||reset_q)&&!rst;
 assign peer_proof=!rst&&!loss&&!exhausted&&!revoke_q&&!reset_q&&proof_armed&&peer_reset_confirmed;
 wire revoke=execute&&cmd_op==REVOKE&&cmd_arg==0&&stop_q&&drained&&active;
 wire reset_transport=execute&&cmd_op==RESET&&cmd_arg==0;
 wire invalidate=revoke||reset_transport||lost_edge;
 assign open_valid=execute&&cmd_op==OPEN&&cmd_arg!=0&&stop_q&&drained&&!active&&peer_proof&&open_ready;
 assign open_session=cmd_arg;
 assign host_abort_valid=execute&&cmd_op==ABORT&&cmd_arg!=0&&stop_q&&stopped&&!active&&
                         peer_proof&&host_pending&&cmd_arg==host_ticket&&host_abort_ready;
 assign host_abort_ticket=cmd_arg;
 wire run=execute&&cmd_op==RUN&&cmd_arg==0&&stop_q&&stopped&&active;
 wire set_stop=execute&&cmd_op==STOP&&cmd_arg==0;
 logic [1:0] verdict;
 always_comb begin
   verdict=REFUSED;
   if(!fresh)verdict=STALE;
   else case(cmd_op)
     STATUS:if(cmd_arg==0)verdict=OK;
     STOP:if(set_stop)verdict=OK;
     REVOKE:if(revoke)verdict=OK;
     RESET:if(reset_transport)verdict=OK;
     ABORT:if(host_abort_valid&&host_abort_accepted)verdict=OK;
     OPEN:if(open_valid&&open_accepted)verdict=OK;
     RUN:if(run)verdict=OK;
     default:verdict=REFUSED;
   endcase
 end
 always_ff @(posedge clk)begin
   if(rst)begin
     stop_q<=1;revoke_q<=0;reset_q<=0;loss_q<=0;
     proof_armed<=0;offer_armed<=0;reply_q<=0;epoch<=1;exhausted<=0;high_water<=0;
     rsp_epoch<=0;rsp_id<=0;rsp_arg<=0;rsp_next_epoch<=0;rsp_op<=0;rsp_result<=REFUSED;
     rsp_status<=0;rsp_session<=0;rsp_ticket<=0;
   end else begin
     loss_q<=loss;
     revoke_q<=revoke;reset_q<=reset_transport;
     if(loss||invalidate||exhausted)stop_q<=1;
     else if(set_stop)stop_q<=1;
     else if(run)stop_q<=0;
     if(invalidate)begin
       if(epoch_full)exhausted<=1;
       else epoch<=epoch+64'd1;
     end
     if(loss||invalidate||revoke_q||reset_q)proof_armed<=0;
     else if(!peer_reset_confirmed)proof_armed<=1;
     if(loss||take)offer_armed<=0;
     else if(!cmd_valid)offer_armed<=1;
     if(reply_q&&rsp_ready)reply_q<=0;
     if(take)begin
       if(fresh)high_water<=cmd_id;
       reply_q<=1;
       rsp_epoch<=cmd_epoch;rsp_id<=cmd_id;rsp_arg<=cmd_arg;rsp_op<=cmd_op;
       rsp_result<=verdict;
       rsp_next_epoch<=(revoke||reset_transport)&&!epoch_full?epoch+64'd1:epoch;
       rsp_status<={exhausted,loss,peer_proof,stop,stopped,drained,active,host_pending};
       rsp_session<=active_session;rsp_ticket<=host_ticket;
     end
   end
 end
endmodule

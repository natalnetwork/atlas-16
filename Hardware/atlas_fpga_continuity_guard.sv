// MIT — standalone FPGA-configuration-lifetime monitor.
// No service-reset input, no clear, no guest/MMIO mapping. Quartus must
// independently qualify power-up initialization, async preset and CDC;
// an external HPS witness must detect clock outage/reconfiguration.
module atlas_fpga_continuity_guard(
 input logic clock,
 input logic host_reset_async,cpu_reset_async,external_loss_async,
 input logic arm_request, // synchronous, trusted protected control only
 output wire seen_host_reset,seen_cpu_reset,
 output logic joint_reset_seen,release_seen,request_low_seen,armed,sticky_loss,
 output wire valid
);
 logic host_seen_raw,cpu_seen_raw;
 logic [1:0] host_seen_pipe,cpu_seen_pipe;
 logic [1:0] host_reset_pipe,cpu_reset_pipe,external_loss_pipe;
 logic prior_request;
 logic continuity_ok;
 wire raw_invalid=host_reset_async||cpu_reset_async||external_loss_async;
 // Cyclone V Quartus Map R1 ignored power-up 0 on asynchronous
 // preset FFs (18061/18010), making sticky loss constant high.
 // Use an asynchronous CLEAR with matching configuration value 0.
 // Release only after continuity_ok was already set on an earlier
 // clean clock; once released it can never be set again.
 wire loss_async=raw_invalid;
 wire release_candidate=joint_reset_seen&&!raw_invalid&&
       host_reset_pipe==0&&cpu_reset_pipe==0&&external_loss_pipe==0;

 // FPGA configuration initialization only. Never connect these state
 // elements to KEY, HPS bridge reset or AFSM/service reset.
 initial begin
    host_seen_raw=0;cpu_seen_raw=0;
    host_seen_pipe=0;cpu_seen_pipe=0;
    host_reset_pipe=0;cpu_reset_pipe=0;external_loss_pipe=2'b11;
    joint_reset_seen=0;release_seen=0;request_low_seen=0;
    armed=0;continuity_ok=0;prior_request=1;
 end
 // The independent reset witness is conservative: only actual
 // sampled assertions count, and joint proof requires simultaneous
 // stable raw levels. A pre-release sub-clock pulse is not authority.
 always_ff @(posedge clock)begin
    host_seen_raw<=host_seen_raw||host_reset_async;
    cpu_seen_raw<=cpu_seen_raw||cpu_reset_async;
 end
 // Raw post-release loss (including before manager arm) must still
 // clear the retention marker even when the guardian clock is stopped.
 always_ff @(posedge clock or posedge loss_async)
    if(loss_async)continuity_ok<=0;
    else if(!release_seen)continuity_ok<=release_candidate;
    else if(host_reset_pipe[1]||cpu_reset_pipe[1]||external_loss_pipe[1])continuity_ok<=0;
 assign sticky_loss=release_seen&&!continuity_ok;

 assign seen_host_reset=host_seen_pipe[1];
 assign seen_cpu_reset=cpu_seen_pipe[1];
 assign valid=armed&&release_seen&&!sticky_loss&&!raw_invalid;

 always_ff @(posedge clock)begin
    host_seen_pipe<={host_seen_pipe[0],host_seen_raw};
    cpu_seen_pipe<={cpu_seen_pipe[0],cpu_seen_raw};
    host_reset_pipe<={host_reset_pipe[0],host_reset_async};
    cpu_reset_pipe<={cpu_reset_pipe[0],cpu_reset_async};
    external_loss_pipe<={external_loss_pipe[0],external_loss_async};
    prior_request<=arm_request;

    // Pipe initialization cannot claim a real reset. Both raw
    // assertions and stable synchronized levels must overlap, with
    // actual latched assertion evidence for each domain.
    if(!joint_reset_seen&&seen_host_reset&&seen_cpu_reset&&
       host_reset_pipe[1]&&cpu_reset_pipe[1]&&host_reset_async&&cpu_reset_async)
        joint_reset_seen<=1;
    if(!release_seen&&release_candidate&&continuity_ok)
        release_seen<=1;
    if(release_seen&&!sticky_loss&&!raw_invalid)begin
        if(!arm_request)request_low_seen<=1;
        if(!armed&&request_low_seen&&arm_request&&!prior_request)armed<=1;
    end
 end
endmodule

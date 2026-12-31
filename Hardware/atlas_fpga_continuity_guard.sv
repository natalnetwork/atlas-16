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
 wire raw_invalid=host_reset_async||cpu_reset_async||external_loss_async;
 // Once the first coordinated release is witnessed, even a pulse
 // before arm must permanently fence this FPGA configuration.
 wire loss_async=release_seen&&raw_invalid;

 // FPGA configuration initialization only. Never connect these state
 // elements to KEY, HPS bridge reset or AFSM/service reset.
 initial begin
    host_seen_raw=0;cpu_seen_raw=0;
    host_seen_pipe=0;cpu_seen_pipe=0;
    host_reset_pipe=0;cpu_reset_pipe=0;external_loss_pipe=2'b11;
    joint_reset_seen=0;release_seen=0;request_low_seen=0;
    armed=0;sticky_loss=0;prior_request=1;
 end
 // Short reset/loss pulses must not be sampled only on a running
 // clock. Physical minimum pulse width/preset path still needs STA.
 always_ff @(posedge clock or posedge host_reset_async)
    if(host_reset_async)host_seen_raw<=1;
    else host_seen_raw<=host_seen_raw||host_reset_pipe[1];
 always_ff @(posedge clock or posedge cpu_reset_async)
    if(cpu_reset_async)cpu_seen_raw<=1;
    else cpu_seen_raw<=cpu_seen_raw||cpu_reset_pipe[1];
 always_ff @(posedge clock or posedge loss_async)
    if(loss_async)sticky_loss<=1;
    else sticky_loss<=sticky_loss||(release_seen&&(host_reset_pipe[1]||cpu_reset_pipe[1]||external_loss_pipe[1]));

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
    if(!release_seen&&joint_reset_seen&&!raw_invalid&&
       host_reset_pipe==0&&cpu_reset_pipe==0&&external_loss_pipe==0)
        release_seen<=1;
    if(release_seen&&!sticky_loss&&!raw_invalid)begin
        if(!arm_request)request_low_seen<=1;
        if(!armed&&request_low_seen&&arm_request&&!prior_request)armed<=1;
    end
 end
endmodule

`timescale 1ns/1ps
// TEST ONLY: pipe into candidate port strobes, no hierarchy writes.
module tb_atlas_file_transport_cosim;
    reg clk=0,rst=1;always #5 clk=~clk;
    reg arm=0,recovered=0,revoke=0;
    reg[63:0] arm_boot=0,arm_lease=0,hboot=0,hlease=0;
    reg[15:0] arm_owner=0,cwd=0,hwd=0;
    reg[31:0] hid=0;
    reg cc=0,hc=0,cio=0,ciow=0,hio=0,hiow=0;
    reg[2:0] ccmd=0,hcmd=0;
    wire arm_ready,armed,req_valid,crdy,hrdy,hcmd_ready,crvalid,hrvalid,crej,hrej,fenced;
    wire[15:0] owner,crd,hrd;
    wire[63:0] boot,lease;
    wire[31:0] rid;
    wire[2:0] state;
    wire[8:0] cpu_words,host_words;
    atlas_file_transport dut(.clk(clk),.rst(rst),.trusted_arm_valid(arm),.trusted_recovered(recovered),
      .trusted_boot(arm_boot),.trusted_lease(arm_lease),.trusted_owner(arm_owner),.trusted_arm_ready(arm_ready),
      .trusted_revoke(revoke),.armed(armed),.state_code(state),.fenced(fenced),.req_valid(req_valid),
      .req_boot(boot),.req_lease(lease),.req_owner(owner),.req_id(rid),
      .cpu_cmd_valid(cc),.cpu_cmd(ccmd),.cpu_io_valid(cio),.cpu_io_write(ciow),.cpu_wdata(cwd),
      .cpu_io_ready(crdy),.cpu_rvalid(crvalid),.cpu_rdata(crd),.cpu_rejected(crej),.cpu_words(cpu_words),
      .host_cmd_valid(hc),.host_cmd(hcmd),.host_boot(hboot),.host_lease(hlease),.host_id(hid),.host_cmd_ready(hcmd_ready),
      .host_io_valid(hio),.host_io_write(hiow),.host_wdata(hwd),.host_io_ready(hrdy),.host_rvalid(hrvalid),
      .host_rdata(hrd),.host_rejected(hrej),.host_words(host_words));
    task tick;begin @(posedge clk);#1;end endtask
    integer rc;
    reg[63:0] op,a,b,c;
    initial begin
      repeat(3)tick;@(negedge clk);rst=0;
      rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
      while(rc==4)begin
        @(negedge clk);
        case(op)
          0:begin arm=1;arm_boot=a;arm_lease=b;arm_owner=c[15:0];recovered=c[16];end
          1:begin cc=1;ccmd=a[2:0];end
          2:begin cio=1;ciow=1;cwd=a[15:0];end
          3:begin cio=1;ciow=0;end
          4:begin hboot=a;hlease=b;hid=c[31:0];end
          5:begin hc=1;hcmd=a[2:0];end
          6:begin hio=1;hiow=0;end
          7:begin hio=1;hiow=1;hwd=a[15:0];end
          8:revoke=1;
          9:rst=1;
          10:;
          11:begin cc=1;ccmd=4;hc=1;hcmd=1;end
          12:begin cio=1;ciow=1;cwd=a[15:0];hio=1;hiow=0;end
          13:begin revoke=1;hc=1;hcmd=3;end
          default:$fatal(1,"bad fixture operation");
        endcase
        tick;
        // sample after the edge, while valid is held. rvalid is
        // produced by the actual registered synchronous RAM read.
        $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",state,armed,fenced,req_valid,
          rid,boot,lease,owner,crej,hrej,crvalid,crd,hrvalid,hrd,cpu_words,host_words,arm_ready);
        $fflush();
        arm=0;recovered=0;revoke=0;cc=0;hc=0;cio=0;hio=0;rst=0;
        rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
      end
      $finish;
    end
endmodule

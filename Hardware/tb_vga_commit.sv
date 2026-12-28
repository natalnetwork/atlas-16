`timescale 1ns/1ps
module tb_vga_commit #(parameter NATIVE_854=0);
    reg sys=0,pix=0,sr=1,pr=1,commit=0,frame=0;
    always #5 sys=~sys;
    always #13 pix=~pix;
    reg [43:0] shadow=44'h000000000ff;
    wire busy,rejected,invalid;
    wire [43:0] cfg;
    reg [43:0] rendered;
    always @(posedge pix) if(pr) rendered<=DEFAULT_CFG;
                         else if(frame) rendered<=cfg;
    atlas_vga_commit #(.NATIVE_854(NATIVE_854)) dut(.sys_clk(sys),.sys_rst(sr),.commit(commit),
        .shadow(shadow),.busy(busy),.rejected(rejected),.invalid(invalid),
        .pixel_clk(pix),.pixel_rst(pr),.frame_start(frame),.pixel_config(cfg));
    integer checks=0,i;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s check=%0d",msg,checks); end
    endtask
    task st; begin @(posedge sys); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    task send(input [43:0] v);
        begin @(negedge sys); shadow=v; commit=1; st; @(negedge sys); commit=0; end
    endtask
    task boundary(input [43:0] exp);
        begin @(negedge pix); frame=1; pt; ck(rendered===exp,"frame samples exact config"); @(negedge pix); frame=0; end
    endtask
    task wait_ack(input logic err);
        begin repeat(6) st; ck(!busy && invalid===err,"ack and matching last-applied error"); end
    endtask
    localparam [43:0] DEFAULT_CFG={NATIVE_854!=0,27'h0,8'h00,8'hff};
    localparam [26:0] LAST_BASE=NATIVE_854?27'h4000000-27'd204960:27'h3ff0000;
    localparam [43:0] GOOD={1'b1,LAST_BASE,8'h13,8'he7};
    localparam [43:0] BAD={1'b1,LAST_BASE+27'd1,8'h51,8'h17};
    localparam [43:0] MONO={1'b0,27'h3ffe000,8'ha3,8'h5c};
    initial begin
        repeat(4) pt;
        ck(!busy&&!rejected&&!invalid,"reset status");
        @(negedge sys); sr=0;
        // A commit may be issued before pixel reset releases.
        send(GOOD); ck(busy&&!rejected,"accepted during pixel reset");
        send(BAD); ck(busy&&rejected,"busy commit rejected");
        @(negedge pix); pr=0;
        boundary(DEFAULT_CFG); // request not synchronized yet
        repeat(5) pt; ck(rendered===DEFAULT_CFG,"no mid-frame apply");
        repeat(6) st; ck(busy&&!invalid,"no ack before boundary");
        boundary(GOOD); wait_ack(0); ck(rejected,"reject persists through ack");
        boundary(GOOD); ck(!busy,"repeat frame no new ack");
        send(BAD); ck(busy&&!rejected&&!invalid,"accepted clears reject, retains old error");
        repeat(5) pt; ck(rendered===GOOD,"bad config deferred");
        boundary(BAD); wait_ack(1);
        send(MONO); ck(busy&&invalid,"old error stays until apply");
        repeat(5) pt; boundary(MONO); wait_ack(NATIVE_854!=0);
        // Repeated snapshots, modifying live shadow with unrelated bits.
        for(i=0;i<20;i=i+1) begin
            send({NATIVE_854?1'b1:i[0],27'h123456+i[26:0],i[7:0],~i[7:0]});
            ck(busy,"busy for each new toggle");
            @(negedge sys); shadow=~shadow;
            repeat(5) pt;
            boundary({NATIVE_854?1'b1:i[0],27'h123456+i[26:0],i[7:0],~i[7:0]});
            wait_ack(0);
        end
        // Coincide frame_start with the destination's capture edge.
        // Send just after a pixel edge, then wait for two sync stages.
        @(negedge pix);
        send(GOOD);
        // Wait until synchronized request is visible, before capture edge.
        wait(dut.req_sync[1]!=dut.ack); #1;
        ck(!dut.pending_valid,"not yet captured");
        @(negedge pix); frame=1; pt;
        ck(rendered!==GOOD && dut.pending_valid,"capture-edge boundary defers");
        @(negedge pix); frame=0;
        repeat(4) st; ck(busy,"coincident edge did not ack");
        boundary(GOOD); wait_ack(0);
        // Reset cancels pending transfer, no stale apply/ack after release.
        send(BAD); repeat(5) pt; ck(busy,"pending before reset");
        @(negedge sys); sr=1; pr=1;
        repeat(4) pt; ck(!busy&&!rejected&&!invalid,"shared reset clears state");
        @(negedge sys); sr=0; @(negedge pix); pr=0;
        repeat(5) pt; boundary(DEFAULT_CFG); wait_ack(0);
        send(MONO); repeat(5) pt; boundary(MONO); wait_ack(NATIVE_854!=0);
        $display("PASS frame commit native854=%0d %0d checks",NATIVE_854,checks); $finish;
    end
    initial begin #100000; $fatal(1,"timeout"); end
endmodule

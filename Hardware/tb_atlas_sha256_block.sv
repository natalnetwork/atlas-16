`timescale 1ns/1ps
// Independent hashlib-generated messages, not a duplicate RTL implementation.
module tb_atlas_sha256_block;
    logic clk=0; always #10 clk=~clk;
    logic rst=1,start=0;
    logic [255:0] state_in=0;
    logic [511:0] block=0;
    wire busy,done;
    wire [255:0] state_out;
    atlas_sha256_block dut(.*);
    localparam logic [255:0] IV=256'h6a09e667bb67ae853c6ef372a54ff53a510e527f9b05688c1f83d9ab5be0cd19;
    integer checks=0,blocks=0,messages=0,fd,n,first,last,count;
    logic [511:0] data;
    logic [255:0] expected,prior;
    string fixture;
    task tick;@(posedge clk);#1;endtask
    task ck(input logic yes,input string msg);
        if(yes!==1'b1)$fatal(1,"%s block %0d message %0d",msg,blocks,messages);else checks++;
    endtask
    initial begin
        if(!$value$plusargs("fixture=%s",fixture))$fatal;
        fd=$fopen(fixture,"r");if(!fd)$fatal;
        repeat(2)tick;@(negedge clk);rst=0;
        while(!$feof(fd))begin
            n=$fscanf(fd,"%d %d %h %h\n",first,last,data,expected);
            if(n!=4)$fatal(1,"bad fixture");
            @(negedge clk);state_in=first?IV:state_out;block=data;start=1;tick;
            ck(busy&&!done,"accepted compression");
            prior=state_out;
            // Host must not perturb an in-flight compression with a second start.
            @(negedge clk);start=1;state_in='1;block='1;tick;
            @(negedge clk);start=0;
            count=1;
            while(busy&&count<66)begin ck(state_out==prior&&!done,"stable old digest during busy");
                tick;count++;end
            ck(done&&!busy&&count==64,"exactly 64 rounds after accept");
            if(last)begin ck(state_out==expected,"independent full SHA-256 digest");messages++;end
            blocks++;
            tick;ck(!done&&!busy,"one-cycle done pulse");
        end
        $fclose(fd);
        @(negedge clk);start=1;state_in=IV;block='0;tick;
        @(negedge clk);start=0;repeat(9)tick;
        @(negedge clk);rst=1;tick;ck(!done&&!busy&&state_out==0,"reset aborts partial block");
        @(negedge clk);rst=0;repeat(70)tick;ck(!done&&!busy,"stale operation cannot finish");
        $display("PASS SHA-256 block engine: %0d messages, %0d blocks, %0d checks",messages,blocks,checks);$finish;
    end
endmodule

`timescale 1ns/1ps
// Independent small-memory fixture exercises all phases and partial tail.
// The physical core defaults to 67,108,864 words; no physical access here.
module tb_xsd_full_memtest;
    localparam N=67;
    reg clk=0;always #10 clk=~clk;
    reg rst=1,initialized=0,backend_fault=0;
    wire req_valid,req_write,rsp_ready;
    wire [25:0] req_addr,position,first_addr,last_addr;
    wire [15:0] req_wdata,first_expected,first_actual,last_expected,last_actual;
    wire [5:0] req_len;
    reg rsp_valid=0,rsp_error=0,rsp_last=0;
    reg [15:0] rsp_data=0,mem[0:N-1];
    wire req_ready=!rst&&!rsp_valid&&remain==0;
    wire [2:0] state_code;
    wire [1:0] phase,first_phase,last_phase;
    wire [31:0] written,verified,errors;
    integer remain=0,addr=0,i,j,checks=0,writes=0,reads=0,tail=0;
    reg inject=0,inject_link=0;
    atlas_xsd_full_memtest #(.WORD_COUNT(N)) dut(.clk(clk),.rst(rst),.initialized(initialized),.backend_fault(backend_fault),
       .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),.req_wdata(req_wdata),.req_len(req_len),
       .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
       .state_code(state_code),.phase(phase),.position(position),.words_written(written),.words_verified(verified),
       .errors(errors),.first_addr(first_addr),.first_expected(first_expected),.first_actual(first_actual),.first_phase(first_phase),
       .last_addr(last_addr),.last_expected(last_expected),.last_actual(last_actual),.last_phase(last_phase));
    task ck(input logic good,input string msg);begin checks=checks+1;if(good!==1'b1)$fatal(1,"%s p=%0d a=%h",msg,phase,position);end endtask
    function automatic [15:0] expected(input integer a,input integer p);
        reg [15:0] v;
        begin
            v=p<2?(16'(a)^16'ha5a5):(16'(a>>16)^16'h5ac3);
            expected=(p%2)?~v:v;
        end
    endfunction
    always @(posedge clk) begin
        if(rst) begin rsp_valid<=0;rsp_error<=0;rsp_last<=0;rsp_data<=0;remain<=0;addr<=0;writes<=0;reads<=0;tail<=0;end
        else begin
            if(!initialized)ck(!req_valid,"no request before init");
            if(req_valid&&req_ready)begin
                ck(req_addr<N&&req_len>0&&req_addr+req_len<=N,"range");
                if(req_write)begin
                    ck(req_len==1&&req_addr==writes%N,"each write in exact order");
                    ck(req_wdata==expected(writes%N,writes/N),"write pattern");
                    mem[req_addr]<=req_wdata;writes<=writes+1;
                    rsp_valid<=1;rsp_data<=0;rsp_last<=1;rsp_error<=0;
                end else begin
                    ck(req_addr==reads%N,"each read in exact order");
                    ck(req_len==(N-req_addr>32?32:N-req_addr),"burst size");
                    if(req_len==3)tail<=tail+1;
                    remain<=req_len;addr<=req_addr;
                end
            end
            if(rsp_valid&&rsp_ready)rsp_valid<=0;
            if(!rsp_valid&&remain>0)begin
                ck(mem[addr]===expected(reads%N,reads/N),"memory written before reading");
                rsp_valid<=1;rsp_last<=remain==1;
                rsp_error<=inject_link&&addr==5;
                rsp_data<=mem[addr] ^ ((inject&&addr==42)?16'h0001:16'h0000);
                remain<=remain-1;addr<=addr+1;reads<=reads+1;
            end
        end
    end
    task reset_case(input logic data_bad,input logic bus_bad);
       begin @(negedge clk);rst=1;initialized=0;inject=data_bad;inject_link=bus_bad;
          repeat(4)@(negedge clk);rst=0;repeat(5)@(negedge clk);initialized=1;
       end
    endtask
    initial begin
       reset_case(0,0);wait(state_code==3);@(negedge clk);
       ck(written==4*N&&verified==4*N&&errors==0&&tail==4,"full clean coverage");
       ck(dut.pattern(26'h3012345,2)==16'h59c2,"high address bits pattern");
       ck(dut.pattern(26'h3012345,3)==16'ha63d,"complement high address");
       repeat(10)@(negedge clk);ck(!req_valid,"clean done stops");
       reset_case(1,0);wait(state_code==3);@(negedge clk);
       ck(written==4*N&&verified==4*N&&errors==4,"continue after mismatch");
       ck(first_addr==42&&last_addr==42&&first_phase==0&&last_phase==3,"first and last addresses/phases");
       ck(first_expected==expected(42,0)&&first_actual==(expected(42,0)^16'h1),"first actual");
       ck(last_expected==expected(42,3)&&last_actual==(expected(42,3)^16'h1),"last actual");
       reset_case(0,1);wait(state_code==4);@(negedge clk);
       ck(written==N&&verified==5&&errors==1&&first_addr==5,"bus error stops");
       ck(!req_valid&&!rsp_ready,"fault fail-stop");
       $display("PASS XSD full address scanner %0d checks, four patterns, complete coverage and errors",checks);$finish;
    end
    initial begin #2000000;$fatal(1,"timeout");end
endmodule

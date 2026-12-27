// MIT, educational fixture; not part of any FPGA project.
`timescale 1ns/1ps
module tb_nand_to_alu;
    logic a,b,sel,cin;
    wire n_and,n_or,n_xor,n_mux,n_sum,n_carry;
    lab_and and_gate(a,b,n_and);
    lab_or or_gate(a,b,n_or);
    lab_xor xor_gate(a,b,n_xor);
    lab_mux mux_gate(a,b,sel,n_mux);
    lab_full_adder fa(a,b,cin,n_sum,n_carry);

    logic [15:0] x,y;
    logic [5:0] comp;
    wire [15:0] gate_out,rtl_out;
    wire gate_zr, gate_ng, rtl_zr, rtl_ng;
    lab_nand_alu gate_alu(x,y,comp,gate_out,gate_zr,gate_ng);
    hack_alu real_alu(x,y,comp,rtl_out,rtl_zr,rtl_ng);

    logic clk=0,rst=0,load=0;
    logic [15:0] d=0;
    wire [15:0] q;
    lab_load_register r(clk,rst,load,d,q);
    integer i,j,k,checks=0;
    logic [1:0] expected;
    logic [15:0] cases [0:11];

    task tick;
        begin #1; clk=1; #1; clk=0; #1; end
    endtask
    task check_q(input logic [15:0] want);
        begin
            if (q !== want) $fatal(1,"register q=%h want=%h",q,want);
            checks=checks+1;
        end
    endtask
    initial begin
        for(i=0;i<16;i=i+1) begin
            {a,b,sel,cin}=i[3:0];
            expected={1'b0,a}+{1'b0,b}+{1'b0,cin};
            #1;
            if ({n_and,n_or,n_xor,n_mux,n_carry,n_sum} !==
                {a&b,a|b,a^b,(sel?b:a),expected})
                $fatal(1,"gate truth tuple %0d",i);
            checks=checks+1;
        end
        cases[0]=0;cases[1]=1;cases[2]=16'hffff;cases[3]=16'h7fff;
        cases[4]=16'h8000;cases[5]=16'h8001;cases[6]=16'h5555;cases[7]=16'haaaa;
        cases[8]=16'h00ff;cases[9]=16'hff00;cases[10]=16'd21;cases[11]=16'd42;
        for(i=0;i<64;i=i+1)
            for(j=0;j<12;j=j+1)
                for(k=0;k<12;k=k+1) begin
                    comp=i[5:0];x=cases[j];y=cases[k];#1;
                    if ({gate_out,gate_zr,gate_ng} !== {rtl_out,rtl_zr,rtl_ng})
                        $fatal(1,"ALU differential comp=%b x=%h y=%h gate=%h rtl=%h",
                               comp,x,y,gate_out,rtl_out);
                    checks=checks+1;
                end
        rst=1;tick;check_q(0);
        rst=0;load=1;d=16'h002a;#1;check_q(0);
        tick;check_q(16'h002a);
        load=0;d=16'hffff;tick;check_q(16'h002a);
        rst=1;#1;check_q(16'h002a);
        tick;check_q(0);
        $display("PASS: %0d complete truth/ALU/register comparisons",checks);
        $finish;
    end
endmodule

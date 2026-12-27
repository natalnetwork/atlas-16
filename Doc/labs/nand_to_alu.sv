// MIT, structural teaching examples only; not Atlas16 production RTL.
// All combinational cells are NAND instances or wires, including zero flag.
module lab_and(input wire a,b,output wire y);
    wire t;
    nand(t,a,b);
    nand(y,t,t);
endmodule

module lab_or(input wire a,b,output wire y);
    wire na,nb;
    nand(na,a,a);
    nand(nb,b,b);
    nand(y,na,nb);
endmodule

module lab_xor(input wire a,b,output wire y);
    wire t,u,v;
    nand(t,a,b);
    nand(u,a,t);
    nand(v,b,t);
    nand(y,u,v);
endmodule

module lab_mux(input wire a,b,s,output wire y);
    wire ns,t,u;
    nand(ns,s,s);
    nand(t,a,ns);
    nand(u,b,s);
    nand(y,t,u);
endmodule

module lab_full_adder(input wire a,b,cin,output wire sum,cout);
    wire gbar,u,v,p,hbar,w,z;
    nand(gbar,a,b);
    nand(u,a,gbar);
    nand(v,b,gbar);
    nand(p,u,v);           // a XOR b
    nand(hbar,p,cin);
    nand(w,p,hbar);
    nand(z,cin,hbar);
    nand(sum,w,z);         // p XOR cin
    nand(cout,gbar,hbar); // (a AND b) OR (p AND cin)
endmodule

module lab_nand_alu(
    input wire [15:0] x,y,
    input wire [5:0] comp,
    output wire [15:0] out,
    output wire zr,ng
);
    wire zx,nx,zy,ny,f,no;
    assign {zx,nx,zy,ny,f,no}=comp;
    wire [15:0] x1,x2,y1,y2,nx1,ny1,band,sum,chosen,nchosen;
    wire [16:0] c;
    assign c[0]=1'b0;
    genvar i;
    generate for(i=0;i<16;i=i+1) begin: bitcell
        lab_mux mx0(x[i],1'b0,zx,x1[i]);
        nand(nx1[i],x1[i],x1[i]);
        lab_mux mx1(x1[i],nx1[i],nx,x2[i]);
        lab_mux my0(y[i],1'b0,zy,y1[i]);
        nand(ny1[i],y1[i],y1[i]);
        lab_mux my1(y1[i],ny1[i],ny,y2[i]);
        lab_and and_bit(x2[i],y2[i],band[i]);
        lab_full_adder add_bit(x2[i],y2[i],c[i],sum[i],c[i+1]);
        lab_mux fun(band[i],sum[i],f,chosen[i]);
        nand(nchosen[i],chosen[i],chosen[i]);
        lab_mux inv(chosen[i],nchosen[i],no,out[i]);
    end endgenerate
    wire [7:0] o1;
    wire [3:0] o2;
    wire [1:0] o3;
    wire any;
    genvar j,k,l;
    generate
        for(j=0;j<8;j=j+1) begin: z1
            lab_or a1(out[2*j],out[2*j+1],o1[j]);
        end
        for(k=0;k<4;k=k+1) begin: z2
            lab_or a2(o1[2*k],o1[2*k+1],o2[k]);
        end
        for(l=0;l<2;l=l+1) begin: z3
            lab_or a3(o2[2*l],o2[2*l+1],o3[l]);
        end
    endgenerate
    lab_or a4(o3[0],o3[1],any);
    nand(zr,any,any);
    assign ng=out[15];
endmodule

// The Nand2Tetris DFF is a stateful primitive; this RTL translates it
// directly into a clocked state element (not a feedback NAND simulation).
module lab_load_register(
    input logic clk,rst,load,input logic [15:0] d,
    output logic [15:0] q
);
    always_ff @(posedge clk) begin
        if(rst) q<=16'h0000;
        else if(load) q<=d;
    end
endmodule

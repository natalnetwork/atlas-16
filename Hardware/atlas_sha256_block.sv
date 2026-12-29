// Iterative SHA-256 compression (FIPS 180-4); no message padding here.
// Network-order block bytes, h0..h7 in descending vector slices.
// One accepted start, 64 round edges, one done pulse. Start while busy ignored.
module atlas_sha256_block(
    input logic clk,rst,start,
    input logic [255:0] state_in,
    input logic [511:0] block,
    output logic busy,done,
    output logic [255:0] state_out
);
    logic [31:0] schedule[0:15];
    logic [31:0] initial_h[0:7];
    logic [31:0] a,b,c,d,e,f,g,h;
    logic [5:0] round;
    wire [3:0] i=round[3:0];
    function automatic logic [31:0] rotr(input logic [31:0] x,input integer n);
        rotr=(x>>n)|(x<<(32-n));
    endfunction
    function automatic logic [31:0] s0(input logic [31:0] x);
        s0=rotr(x,7)^rotr(x,18)^(x>>3);
    endfunction
    function automatic logic [31:0] s1(input logic [31:0] x);
        s1=rotr(x,17)^rotr(x,19)^(x>>10);
    endfunction
    function automatic logic [31:0] S0(input logic [31:0] x);
        S0=rotr(x,2)^rotr(x,13)^rotr(x,22);
    endfunction
    function automatic logic [31:0] S1(input logic [31:0] x);
        S1=rotr(x,6)^rotr(x,11)^rotr(x,25);
    endfunction
    function automatic logic [31:0] k(input logic [5:0] r);
        case(r)
             0:k=32'h428a2f98;  1:k=32'h71374491;  2:k=32'hb5c0fbcf;  3:k=32'he9b5dba5;
             4:k=32'h3956c25b;  5:k=32'h59f111f1;  6:k=32'h923f82a4;  7:k=32'hab1c5ed5;
             8:k=32'hd807aa98;  9:k=32'h12835b01; 10:k=32'h243185be; 11:k=32'h550c7dc3;
            12:k=32'h72be5d74; 13:k=32'h80deb1fe; 14:k=32'h9bdc06a7; 15:k=32'hc19bf174;
            16:k=32'he49b69c1; 17:k=32'hefbe4786; 18:k=32'h0fc19dc6; 19:k=32'h240ca1cc;
            20:k=32'h2de92c6f; 21:k=32'h4a7484aa; 22:k=32'h5cb0a9dc; 23:k=32'h76f988da;
            24:k=32'h983e5152; 25:k=32'ha831c66d; 26:k=32'hb00327c8; 27:k=32'hbf597fc7;
            28:k=32'hc6e00bf3; 29:k=32'hd5a79147; 30:k=32'h06ca6351; 31:k=32'h14292967;
            32:k=32'h27b70a85; 33:k=32'h2e1b2138; 34:k=32'h4d2c6dfc; 35:k=32'h53380d13;
            36:k=32'h650a7354; 37:k=32'h766a0abb; 38:k=32'h81c2c92e; 39:k=32'h92722c85;
            40:k=32'ha2bfe8a1; 41:k=32'ha81a664b; 42:k=32'hc24b8b70; 43:k=32'hc76c51a3;
            44:k=32'hd192e819; 45:k=32'hd6990624; 46:k=32'hf40e3585; 47:k=32'h106aa070;
            48:k=32'h19a4c116; 49:k=32'h1e376c08; 50:k=32'h2748774c; 51:k=32'h34b0bcb5;
            52:k=32'h391c0cb3; 53:k=32'h4ed8aa4a; 54:k=32'h5b9cca4f; 55:k=32'h682e6ff3;
            56:k=32'h748f82ee; 57:k=32'h78a5636f; 58:k=32'h84c87814; 59:k=32'h8cc70208;
            60:k=32'h90befffa; 61:k=32'ha4506ceb; 62:k=32'hbef9a3f7; 63:k=32'hc67178f2;
            default:k=0;
        endcase
    endfunction
    wire [31:0] w=round<16?schedule[i]:
        s1(schedule[4'(i+4'd14)])+schedule[4'(i+4'd9)]+s0(schedule[4'(i+4'd1)])+schedule[i];
    wire [31:0] t1=h+S1(e)+((e&f)^((~e)&g))+k(round)+w;
    wire [31:0] t2=S0(a)+((a&b)^(a&c)^(b&c));
    always_ff @(posedge clk)begin
        if(rst)begin
            busy<=0;done<=0;round<=0;state_out<=0;
            a<=0;b<=0;c<=0;d<=0;e<=0;f<=0;g<=0;h<=0;
            for(integer j=0;j<16;j++)schedule[j]<=0;
            for(integer j=0;j<8;j++)initial_h[j]<=0;
        end else begin
            done<=0;
            if(!busy&&start)begin
                for(integer j=0;j<16;j++)schedule[j]<=block[511-j*32-:32];
                for(integer j=0;j<8;j++)initial_h[j]<=state_in[255-j*32-:32];
                {a,b,c,d,e,f,g,h}<=state_in;
                busy<=1;round<=0;
            end else if(busy)begin
                if(round>=16)schedule[i]<=w;
                a<=t1+t2;b<=a;c<=b;d<=c;e<=d+t1;f<=e;g<=f;h<=g;
                if(round==63)begin
                    state_out<={initial_h[0]+t1+t2,initial_h[1]+a,
                        initial_h[2]+b,initial_h[3]+c,initial_h[4]+d+t1,
                        initial_h[5]+e,initial_h[6]+f,initial_h[7]+g};
                    busy<=0;done<=1;
                end else round<=round+6'd1;
            end
        end
    end
endmodule

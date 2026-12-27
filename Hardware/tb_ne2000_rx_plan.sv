`timescale 1ns/1ps
module tb_ne2000_rx_plan;
    logic [7:0] pstart,pstop,bnry,curr;
    logic [15:0] frame_len;
    wire [1:0] result;
    wire [7:0] next_page;
    wire [15:0] count,start_addr,first_len,second_len;
    atlas_ne2000_rx_plan dut(.*);
    integer f,n,rows,i;
    integer st,sp,b,c,l,r,np,bc,addr,fl,sl;
    string vectors;
    initial begin
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        f=$fopen(vectors,"r");
        for(i=0;i<rows;i=i+1)begin
            n=$fscanf(f,"%h %h %h %h %h %h %h %h %h %h %h\n",st,sp,b,c,l,r,np,bc,addr,fl,sl);
            if(n!=11)$fatal(1,"truncated %0d",i);
            pstart=st;pstop=sp;bnry=b;curr=c;frame_len=l;#1;
            if({result,next_page,count,start_addr,first_len,second_len}!==
               {r[1:0],np[7:0],bc[15:0],addr[15:0],fl[15:0],sl[15:0]})
               $fatal(1,"row %0d ring=%h..%h bnry=%h curr=%h length=%d result=%d next=%h count=%d start=%h first=%d second=%d expected %d %h %d %h %d %d",
                       i,pstart,pstop,bnry,curr,frame_len,result,next_page,count,start_addr,first_len,second_len,r,np,bc,addr,fl,sl);
        end
        $display("PASS RX ring planner %0d independent geometries/lengths",rows);$finish;
    end
endmodule

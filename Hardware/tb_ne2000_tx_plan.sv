`timescale 1ns/1ps
module tb_ne2000_tx_plan;
    logic [7:0] pstart,pstop,bnry,curr,tpsr;
    logic [15:0] tbcr;
    wire valid;
    wire [15:0] start_addr,frame_len;
    atlas_ne2000_tx_plan dut(.*);
    integer fd,rows,n,i,st,sp,b,c,tx,l,want,base,count;
    string vectors;
    initial begin
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("rows=%d",rows))$fatal(1,"vectors");
        fd=$fopen(vectors,"r");
        for(i=0;i<rows;i=i+1)begin
            n=$fscanf(fd,"%h %h %h %h %h %h %h %h %h\n",st,sp,b,c,tx,l,want,base,count);
            if(n!=9)$fatal(1,"bad vector");
            pstart=st;pstop=sp;bnry=b;curr=c;tpsr=tx;tbcr=l;
            #1;
            if(valid!==1'(want)||start_addr!==16'(base)||frame_len!==16'(count))
                $fatal(1,"case %0d st=%h sp=%h b=%h c=%h tx=%h len=%h actual %b %h %h expected %d %h %h",i,pstart,pstop,bnry,curr,tpsr,tbcr,valid,start_addr,frame_len,want,base,count);
        end
        $display("PASS TX partition planner %0d independent descriptors",rows);$finish;
    end
endmodule

`timescale 1ns/1ps
// Independent *test* MMIO/DDR model for actual native CPU dialog drawing.
// Functional comparison only, not the synthesized GPU/DDR or timing model.
module tb_atlas_dialog_video_model(
 input logic clk,retire,ri,we,
 input logic [15:0] addr,dout,
 input logic active_app_bank,
 input logic [14:0] timer_vector,
 output wire [15:0] rdata,
 output wire mapped,
 output logic [1:0] front=0,
 output logic mode=1
);
 localparam integer A=32'h40000,B=32'h80000,SPAN=204960;
 logic [15:0] surface_a[0:SPAN-1],surface_b[0:SPAN-1];
 logic [15:0] banks[0:28671],tile[0:4095],cursor_shadow[0:5],cursor_live[0:5];
 logic [15:0] bank=16'h400b;
 logic [15:0] dest_lo=0,dest_hi=0,blit_w=0,blit_h=0,blit_color=0,blit_mode=0;
 logic [15:0] fb_lo=0,fb_hi=0,vga_mode=0;
 integer busy=0,acks=0,starts=0,commits=0;
 logic request=0;
 wire aperture=addr>=16'h7000&&addr<=16'h7fff;
 wire [13:0] bank_id=bank[13:0];
 wire [31:0] word_addr={6'd0,bank_id,12'd0}+{20'd0,addr[11:0]};
 wire app_access=aperture&&bank_id>=208&&bank_id<=214;
 wire tile_access=aperture&&bank_id==192;
 wire surface_a_access=aperture&&word_addr>=A&&word_addr<A+SPAN;
 wire surface_b_access=aperture&&word_addr>=B&&word_addr<B+SPAN;
 wire [14:0] app_addr=(bank_id-14'd208)*4096+addr[11:0];
 wire [15:0] bank_rdata=banks[app_addr];
 wire [15:0] tile_rdata=tile[addr[11:0]];
 wire [15:0] a_rdata=surface_a[word_addr-A],b_rdata=surface_b[word_addr-B];
 assign mapped=aperture||addr==16'h6430||addr==16'h6085||addr==16'h620a||addr==16'h6007||
   addr==16'h6470||addr==16'h6471||addr==16'h6472||addr==16'h6474||addr==16'h647a||
   addr==16'h6107||(addr>=16'h6440&&addr<=16'h6443)||addr==16'h6081||addr==16'h6083||
   addr==16'h6001||addr==16'h6002||addr==16'h6003||addr==16'h6006||addr==16'h6084||
   (addr>=16'h6100&&addr<=16'h6106)||addr==16'h6473||
   addr==16'h6202||addr==16'h6203||addr==16'h6204||addr==16'h6205||addr==16'h6206||addr==16'h6208||addr==16'h6209;
 assign rdata=app_access?bank_rdata:tile_access?tile_rdata:surface_a_access?a_rdata:surface_b_access?b_rdata:
   addr==16'h6430 ? bank:addr==16'h6085 ? (mode ? 16'h8004:16'h8000):addr==16'h620a ? (busy!=0 ? 16'd1:16'd0):
   addr==16'h6470 ? 16'd1:addr==16'h6471 ? 16'd4:addr==16'h6472 ? 16'd8:addr==16'h647a ? {1'b0,timer_vector}:
   addr==16'h6107 ? 16'hc016:addr==16'h6081 ? 16'd1:16'd0;
 task must(input bit ok,input string msg);
  if(ok!==1'b1)$fatal(1,"video %s addr=%h bank=%h front=%d val=%h",msg,addr,bank,front,dout);
 endtask
 task write_surface(input integer word_index,input [15:0] value);
 begin
  if(word_index>=A&&word_index<A+SPAN)begin must(front!=0,"no writing front A");surface_a[word_index-A]=value;end
  else if(word_index>=B&&word_index<B+SPAN)begin must(front!=1,"no writing front B");surface_b[word_index-B]=value;end
  else $fatal(1,"outside independent video surface %h",word_index);
 end endtask
 function automatic [15:0] read_surface(input integer word_index);
  if(word_index>=A&&word_index<A+SPAN)read_surface=surface_a[word_index-A];
  else if(word_index>=B&&word_index<B+SPAN)read_surface=surface_b[word_index-B];
  else read_surface=16'hxxxx;
 endfunction
 integer x,y,windex;reg [15:0] old;
 // Blocking writes are intentional: this is an independent simulation
 // model of the effect of a commanded rectangle, not synthesizeable RTL.
 always @(posedge clk)if(retire)begin
  if(ri&&!we)begin
   if(addr==16'h620a&&busy!=0)busy<=busy-1;
   if(aperture)begin
    must(app_access||tile_access||surface_a_access||surface_b_access,"bounded aperture read");
    if(surface_a_access)must(front!=0,"no reading front A as back work");
    if(surface_b_access)must(front!=1,"no reading front B as back work");
    if(app_access&&((bank_id==208+active_app_bank)||(bank_id==210+active_app_bank)||bank_id==213))must(bank[14],"active bank read-only");
   end
  end
  if(we&&mapped)begin
   if(addr==16'h6430)bank<=dout;
   else if(app_access)begin
    must(!bank[14]&&(bank_id==209-active_app_bank||bank_id==211-active_app_bank||bank_id==212),"inactive bank only");
    banks[app_addr]=dout;
   end else if(tile_access)begin must(!cursor_live[4]&&addr<28800,"cursor backing");tile[addr[11:0]]=dout;end
   else if(surface_a_access||surface_b_access)begin must(!bank[14],"writable back aperture");write_surface(word_addr,dout);end
   else case(addr)
    16'h6202:dest_lo<=dout;
    16'h6203:dest_hi<=dout;
    16'h6204:blit_w<=dout;
    16'h6205:blit_h<=dout;
    16'h6206:blit_color<=dout;
    16'h6208:blit_mode<=dout;
    16'h6209:begin
     must(blit_mode==1&&blit_color<=255&&blit_w>0&&blit_w<=854&&blit_h>0&&blit_h<=480&&busy==0,"bounded fill");
     starts<=starts+1;busy<=3;
     for(y=0;y<blit_h;y++)for(x=0;x<blit_w;x=x+2)begin
      windex={dest_hi,dest_lo}+y*427+x/2;old=read_surface(windex);
      write_surface(windex,{blit_color[7:0],x+1<blit_w?blit_color[7:0]:old[7:0]});
     end
    end
    16'h6001:vga_mode<=dout;
    16'h6002:fb_lo<=dout;
    16'h6003:fb_hi<=dout;
    16'h6006:begin
     must(vga_mode==1&&fb_lo==0&&(fb_hi==4||fb_hi==8)&&busy==0,"only known complete surface");
     front<=fb_hi==4 ? 0:1;request<=1;acks<=0;commits<=commits+1;
    end
    16'h6473:begin must(request&&dout==8,"vblank ACK");acks<=acks+1;end
    16'h6084:begin must(request&&acks==2&&dout==1,"only confirmed graphics mode");mode<=1;end
    16'h6100,16'h6101,16'h6102,16'h6103,16'h6104,16'h6105:cursor_shadow[addr[2:0]]<=dout;
    16'h6106:begin must(dout==16'hc016,"cursor publish");for(x=0;x<6;x++)cursor_live[x]<=cursor_shadow[x];end
    default:$fatal(1,"unexpected video write %h",addr);
   endcase
  end
 end
endmodule

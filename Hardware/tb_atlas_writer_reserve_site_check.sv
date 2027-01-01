// Isolated test of the exact native Writer access-site filter.
// The inputs represent independent trusted facts, NOT guest RAM grants.
module tb_atlas_writer_reserve_site_check;
  logic image_trusted,code_protected,owner_live,phase_authorized,reset,irq_active,front_valid,front;
  logic [2:0] page;
  logic [14:0] pc;
  logic [15:0] instruction,gate,event_id;
  logic write_access;
  logic [11:0] offset;
  wire allowed;
  integer checks=0;
  atlas_writer_reserve_site_check dut(.*);
  task automatic check(input bit expected);
    #1;checks++;
    if(allowed !== expected) $fatal(1,"site page=%d pc=%d inst=%h write=%b offset=%d front=%b: got %b expected %b",page,pc,instruction,write_access,offset,front,allowed,expected);
  endtask
  task automatic good_context;
    image_trusted=1;code_protected=1;owner_live=1;phase_authorized=1;
    reset=0;irq_active=0;front_valid=1;front=0;
    page=2;pc=30629;instruction=16'hfc10;gate=13;event_id=25;
    write_access=0;offset=0;
  endtask
  task automatic exhaust(input integer p,input integer addr,input logic [15:0] word,
                         input bit wr,input integer lo,input integer hi,
                         input integer altlo,input integer althi);
    good_context();
    page=p;pc=addr;instruction=word;gate=(p==2)?13:12;event_id=(p==2)?25:24;
    for(integer f=0;f<2;f++)begin
      front=f;
      for(integer a=0;a<4096;a++)begin
        offset=a;
        for(integer w=0;w<2;w++)begin
          write_access=w;
          check((w==wr)&&((f==0)?(a>=lo&&a<=hi):(a>=altlo&&a<=althi)));
        end
      end
    end
    write_access=wr;front=0;offset=lo;check(1);
    // Exact match on all fields; mismatch and unknown must never authorize.
    pc=addr+1;check(0);pc=addr;instruction=word^1;check(0);instruction=word;
    page=p^1;check(0);page=p;
    gate=gate+256;check(0);gate=gate-256;
    event_id=event_id+256;check(0);event_id=event_id-256;
    image_trusted=0;check(0);image_trusted=1'bx;check(0);image_trusted=1;
    code_protected=0;check(0);code_protected=1'bx;check(0);code_protected=1;
    owner_live=0;check(0);owner_live=1'bx;check(0);owner_live=1;
    phase_authorized=0;check(0);phase_authorized=1'bx;check(0);phase_authorized=1;
    reset=1;check(0);reset=1'bx;check(0);reset=0;
    irq_active=1;check(0);irq_active=1'bx;check(0);irq_active=0;
    front_valid=0;check(0);front_valid=1'bx;check(0);front_valid=1;
    front=1'bx;check(0);front=0;
    write_access=1'bx;check(0);write_access=wr;
    offset=12'bx;check(0);offset=lo;
    pc=15'bx;check(0);pc=addr;
    instruction=16'bx;check(0);instruction=word;
    page=3'bx;check(0);page=p;
    gate=16'bx;check(0);gate=(p==2)?13:12;
    event_id=16'bx;check(0);event_id=(p==2)?25:24;
    check(1);
  endtask
  initial begin
    good_context();check(1);
    exhaust(2,30629,16'hfc10,0,0,7,0,7);
    exhaust(2,30651,16'hfc10,0,32,87,32,87);
    exhaust(2,30673,16'hfc10,0,8,15,8,15);
    exhaust(2,30695,16'hfc10,0,88,143,88,143);
    exhaust(2,31363,16'hf4d0,0,200,2202,200,2202);
    exhaust(4,28291,16'he308,1,0,7,8,15);
    exhaust(4,28313,16'he308,1,32,87,88,143);
    exhaust(4,28348,16'hf4d0,0,0,7,8,15);
    exhaust(4,28372,16'hf4d0,0,32,87,88,143);
    exhaust(4,28748,16'he308,1,200,2202,200,2202);
    exhaust(4,28785,16'hf4d0,0,200,2202,200,2202);
    $display("PASS isolated Writer exact site filter: %0d four-state checks; no physical allocation",checks);
    $finish;
  end
endmodule

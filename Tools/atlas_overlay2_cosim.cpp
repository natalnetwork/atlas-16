// Offline test adapter only: a subprocess controls a Verilated logical top.
// No device files, physical addresses, network or real FPGA access.
#include "Vatlas_overlay2_cosim_top.h"
#include "verilated.h"
#include <iostream>
#include <sstream>
#include <iomanip>
#include <string>
#include <stdexcept>
using Model=Vatlas_overlay2_cosim_top;
static void tick(Model& t) { t.clk=0;t.eval();t.clk=1;t.eval();t.clk=0;t.eval(); }
static std::string digest(const Model& t) {
    std::ostringstream s;s<<std::hex<<std::setfill('0');
    for(int i=7;i>=0;--i)s<<std::setw(8)<<t.verified_digest[i];
    return s.str();
}
static void status(const Model& t) {
    std::cout<<"S "<<t.capability<<" "<<t.current_epoch<<" "<<t.next_sequence<<" "<<unsigned(t.phase)
        <<" "<<unsigned(t.host_hold)<<" "<<unsigned(t.cpu_blocked)<<" "<<unsigned(t.image_ready)
        <<" "<<unsigned(t.published_pages)<<" "<<t.written_words<<" "<<t.verified_words<<" "<<digest(t)<<" "<<unsigned(t.lease_valid)<<" "<<unsigned(t.load_active)<<" "<<unsigned(t.verify_pending)
        <<" "<<t.retires<<" "<<t.bank_switches<<" "<<t.irq_entries<<" "<<t.irq_returns
        <<" "<<t.signature0<<" "<<t.signature1<<" "<<t.signature2<<" "<<t.signature_done<<" "<<unsigned(t.overlay_trap)<<std::endl;
}
int main(int argc,char** argv) {
    Verilated::commandArgs(argc,argv);Model t;
    t.clk=0;t.reset=1;t.lease_valid=0;t.req_valid=0;t.rsp_ready=0;
    for(int i=0;i<5;i++)tick(t);
    t.reset=0;t.lease_valid=1;for(int i=0;i<12;i++)tick(t);
    try {
        std::string line;
        while(std::getline(std::cin,line)) {
            std::istringstream in(line);char kind;in>>kind;
            if(kind=='S'){status(t);continue;}
            if(kind=='L'){unsigned v;if(!(in>>v)||v>1)throw std::runtime_error("lease");
                t.lease_valid=v;for(int i=0;i<4;i++)tick(t);status(t);continue;}
            if(kind=='T'){unsigned n;if(!(in>>n)||n>1000000)throw std::runtime_error("ticks");
                for(unsigned i=0;i<n;i++)tick(t);status(t);continue;}
            if(kind=='R'){
                unsigned op,pages,address,word;uint64_t epoch,seq;std::string hash,extra;
                if(!(in>>op>>epoch>>seq>>pages>>address>>word>>hash)||op>15||epoch>0xffffffffULL||seq>0xffffffffULL||pages>15||address>131071||word>65535||hash.size()!=64||hash.find_first_not_of("0123456789abcdef")!=std::string::npos||(in>>extra))
                    throw std::runtime_error("request");
                for(int i=0;i<8;i++)t.req_digest[7-i]=std::stoul(hash.substr(i*8,8),nullptr,16);
                if(!t.req_ready)throw std::runtime_error("not ready");
                t.req_opcode=op;t.req_epoch=epoch;t.req_sequence=seq;t.req_pages=pages;t.req_address=address;t.req_word=word;
                t.req_valid=1;tick(t);t.req_valid=0;
                unsigned n=0;while(!t.rsp_valid&&n++<256)tick(t);
                if(!t.rsp_valid)throw std::runtime_error("response timeout");
                auto ep=t.rsp_epoch,sq=t.rsp_sequence;auto code=unsigned(t.rsp_code);auto value=t.rsp_word;
                t.rsp_ready=1;tick(t);t.rsp_ready=0;
                std::cout<<"R "<<ep<<" "<<sq<<" "<<code<<" "<<value<<std::endl;continue;
            }
            if(kind=='Q'){t.lease_valid=0;tick(t);break;}
            throw std::runtime_error("unknown test frame");
        }
        t.final();return 0;
    } catch(const std::exception& e){t.lease_valid=0;tick(t);std::cerr<<e.what()<<std::endl;return 1;}
}

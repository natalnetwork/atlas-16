#!/usr/bin/env python3
"""Derive source-only candidate shell, exact old board pins.
The independent supervisor provider is intentionally unresolved.
No QSF, fit, programming, generated IP or MMIO authority.
"""
import argparse,hashlib,json
from pathlib import Path
from review_overlay_qsys_files import EXPORTED
from review_file_qsys import WINDOWS,roles,invert
from verify_extended_hps import require
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv"
TOP="atlas_file_hps_board_top"
PROVIDER="atlas_file_board_supervisor_provider"
PROVIDER_PORTS={
    "clk":("input",1),"reset":("input",1),"board_ready":("input",1),
    "overlay_session_ready":("input",1),"overlay_target_lease_valid":("input",1),"overlay_device_drained":("input",1),
    "overlay_host_armed":("input",1),"overlay_host_drained":("input",1),"overlay_host_protocol_fault":("input",1),
    "afsb_quiescent":("input",1),"afge_quiescent":("input",1),"rom_trusted":("input",1),"core_hold":("input",1),
    "loader_phase":("input",4),"loader_digest":("input",256),"owner_enabled":("input",1),"management_access":("input",1),
    "native_owner_live":("input",1),"native_grant_active":("input",1),"native_armed":("input",1),
    "overlay_lease_request":("output",1),"trusted_manager_request":("output",1),"trusted_owner_request":("output",1),
    "trusted_owner_recovered":("output",1),"trusted_owner_boot":("output",64),"trusted_owner_lease":("output",64),
    "trusted_owner_id":("output",16)
}
def replace_once(s,old,new):
    require(s.count(old)==1,"unexpected old board source anchor "+old)
    return s.replace(old,new,1)
def wire(n,w=1):return "    wire "+(f"[{w-1}:0] " if w>1 else "")+n+";"
def bindings(mapping):return ",\n".join(f"        .{n}({v})" for n,v in mapping.items())
def render():
    s=BASE.read_text()
    s=replace_once(s,"module atlas_hps_ddr_board_top #(","module "+TOP+" #(")
    s="// SOURCE ONLY: independent trusted supervisor provider intentionally missing.\n// Do not fit/program or assign authority signals to physical pins.\n"+s
    qsys={n:("CLOCK_50" if n=="overlay_device_clk_clk" else n) for n in EXPORTED}
    qsys.update({f"file_{bus}_{role}":f"file_{bus}_{role}" for bus,(width,_,_) in WINDOWS.items() for role in roles(width)})
    decl=[wire(n,w) for n,(_,w) in EXPORTED.items() if n!="overlay_device_clk_clk"]
    decl += [wire(f"file_{bus}_{role}",w) for bus,(width,_,_) in WINDOWS.items() for role,(_,w) in roles(width).items()]
    fields={"file_mode_ready":1,"file_board_ready":1,"services_reset":1,"file_core_hold":1,"file_rom_trusted":1,
            "file_management_access":1,"file_owner_enabled":1,"file_owner_recovered":1,"file_owner_boot":64,"file_owner_lease":64,
            "file_owner_id":16,"afsb_quiescent":1,"afge_quiescent":1,"file_native_owner_live":1,"file_native_grant_active":1,
            "file_native_armed":1,"file_native_service":1,"file_native_echo":1,"file_loader_phase":4,"file_loader_digest":256,
            "file_load_cmd":5,"file_load_pages":4,"file_load_addr":17,"file_load_data":16,"file_image_ready":1,"file_cpu_blocked":1,
            "file_load_active":1,"file_verify_pending":1,"file_loader_fault":1,"file_selector_fault":1,"file_irq_fault":1,
            "file_overlay_trap":1,"file_written_words":17,"file_verified_words":17,"file_verified_data":16,"file_published_pages":4}
    decl += [wire(n,w) for n,w in fields.items()]
    decl += [wire(n,w) for n,(di,w) in PROVIDER_PORTS.items() if di=="output" and n!="overlay_lease_request"]
    provider={"clk":"CLOCK_50","reset":"services_reset","board_ready":"file_board_ready",
      "overlay_session_ready":"overlay_device_session_ready","overlay_target_lease_valid":"overlay_device_lease_valid",
      "overlay_device_drained":"overlay_device_drained","overlay_host_armed":"overlay_host_armed","overlay_host_drained":"overlay_host_drained",
      "overlay_host_protocol_fault":"overlay_host_protocol_fault","afsb_quiescent":"afsb_quiescent","afge_quiescent":"afge_quiescent",
      "rom_trusted":"file_rom_trusted","core_hold":"file_core_hold","loader_phase":"file_loader_phase","loader_digest":"file_loader_digest",
      "owner_enabled":"file_owner_enabled","management_access":"file_management_access",
      "native_owner_live":"file_native_owner_live","native_grant_active":"file_native_grant_active","native_armed":"file_native_armed",
      "overlay_lease_request":"overlay_supervisor_lease_request"}
    provider.update({n:n for n in PROVIDER_PORTS if n.startswith("trusted_")})
    require(set(provider)==set(PROVIDER_PORTS),"provider contract drift")
    services={"clk":"CLOCK_50","reset":"services_reset","board_ready":"file_board_ready","loader_lease":"overlay_device_lease_valid",
       "overlay_address":"overlay_device_address","overlay_read":"overlay_device_read","overlay_write":"overlay_device_write",
       "overlay_byteenable":"overlay_device_byteenable","overlay_writedata":"overlay_device_writedata",
       "overlay_readdata":"overlay_device_readdata","overlay_waitrequest":"overlay_device_waitrequest",
       "afsb_quiescent":"afsb_quiescent","afge_quiescent":"afge_quiescent",
       "core_hold":"file_core_hold","rom_trusted":"file_rom_trusted","management_access":"file_management_access",
       "owner_enabled":"file_owner_enabled","owner_recovered":"file_owner_recovered","owner_boot":"file_owner_boot",
       "owner_lease":"file_owner_lease","owner_id":"file_owner_id","load_cmd":"file_load_cmd","load_pages":"file_load_pages",
       "load_addr":"file_load_addr","load_data":"file_load_data","image_ready":"file_image_ready","cpu_blocked":"file_cpu_blocked",
       "load_active":"file_load_active","verify_pending":"file_verify_pending","loader_fault":"file_loader_fault",
       "selector_fault":"file_selector_fault","irq_fault":"file_irq_fault","overlay_trap":"file_overlay_trap","written_words":"file_written_words",
       "verified_words":"file_verified_words","verified_read_data":"file_verified_data","published_pages":"file_published_pages",
       "loader_phase":"file_loader_phase","loader_digest":"file_loader_digest"}
    services.update({n:n for n in PROVIDER_PORTS if n.startswith("trusted_")})
    insert="\n".join(decl)+"\n    assign file_board_ready=file_mode_ready&&guard_enabled&&!client_hold&&pixel_clock_ready;\n    assign services_reset=!file_board_ready;\n"
    insert+="    // Deliberately unresolved: real independent durable authority, not a physical I/O pin or MMIO bit.\n"
    insert+=f"    {PROVIDER} authority_provider(\n"+bindings(provider)+"\n    );\n"
    insert+="    atlas_file_board_services file_services(\n"+bindings(services)+"\n    );\n"
    s=replace_once(s,"    atlas_ddr_hps hps_sys(",insert+"    atlas_file_hps hps_sys(")
    anchor=".hps_0_hps_io_hps_io_gpio_inst_GPIO61(HPS_GSENSOR_INT)\n    );"
    s=replace_once(s,anchor,anchor[:-len("\n    );")]+",\n"+bindings(qsys)+"\n    );")
    # DDR host-control reset still holds the old core. The overlay hold,
    # exact ROM SHA, and typed RUN ACK replace the legacy boot-halt gate;
    # normal mailbox halt/reset can still stop the processor.
    s=replace_once(s,".USE_HPS_DDR(1),.HPS_BOOT_HALT(1),",".USE_HPS_DDR(1),.HPS_BOOT_HALT(0),.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.OVERLAY_SELECTOR_FIXTURE(16'h64a0),.FILE_SERVICE_CANDIDATE(1),")
    core={"OVERLAY_HOST_HOLD":"file_core_hold","OVERLAY_LOAD_CMD":"file_load_cmd","OVERLAY_LOAD_PAGES":"file_load_pages",
          "OVERLAY_LOAD_ADDR":"file_load_addr","OVERLAY_LOAD_DATA":"file_load_data","OVERLAY_IMAGE_READY":"file_image_ready",
          "OVERLAY_CPU_BLOCKED":"file_cpu_blocked","OVERLAY_LOAD_ACTIVE":"file_load_active","OVERLAY_VERIFY_PENDING":"file_verify_pending",
          "OVERLAY_LOADER_FAULT":"file_loader_fault","OVERLAY_WRITTEN_WORDS":"file_written_words","OVERLAY_VERIFIED_WORDS":"file_verified_words",
          "OVERLAY_VERIFIED_DATA":"file_verified_data","OVERLAY_PUBLISHED_PAGES":"file_published_pages","OVERLAY_SELECTOR_FAULT":"file_selector_fault",
          "OVERLAY_IRQ_FAULT":"file_irq_fault","OVERLAY_TRAP":"file_overlay_trap","FILE_H_CLK":"CLOCK_50","FILE_H_ACCESS":"file_management_access",
          "FILE_ROM_TRUSTED":"file_rom_trusted","FILE_OWNER_ENABLED":"file_owner_enabled","FILE_OWNER_RECOVERED":"file_owner_recovered",
          "FILE_OWNER_BOOT":"file_owner_boot","FILE_OWNER_LEASE":"file_owner_lease","FILE_OWNER_ID":"file_owner_id",
          "FILE_AFSB_QUIESCENT":"afsb_quiescent","FILE_AFGE_QUIESCENT":"afge_quiescent","FILE_MODE_READY":"file_mode_ready",
          "FILE_OWNER_LIVE":"file_native_owner_live","FILE_GRANT_ACTIVE":"file_native_grant_active","FILE_ARMED":"file_native_armed",
          "FILE_SERVICE_ACTIVE":"file_native_service","FILE_ECHO_SCOPE":"file_native_echo"}
    for bus in WINDOWS:
        for role,port in (("address","ADDR"),("read","READ"),("write","WRITE"),("byteenable","BE"),("writedata","WDATA"),("readdata","RDATA"),("waitrequest","WAIT")):
            core[f"FILE_{bus.upper()}_{port}"]=f"file_{bus}_{role}"
    s=replace_once(s,".HDMI_AUDIO_FAULT_EVENT(audio_fault_event));",".HDMI_AUDIO_FAULT_EVENT(audio_fault_event),\n"+bindings(core)+"\n    );")
    return s
def derive(destination:Path):
    dest=destination.absolute()
    if dest.exists():raise FileExistsError(dest)
    source=render();dest.mkdir(parents=True,exist_ok=False)
    (dest/(TOP+".sv")).write_text(source)
    (dest/"source_only.json").write_text(json.dumps({"status":"source_only_authority_provider_missing","top":TOP,
        "base_source_sha256":hashlib.sha256(BASE.read_bytes()).hexdigest(),"candidate_sha256":hashlib.sha256(source.encode()).hexdigest(),
        "provider":PROVIDER,"provider_ports":PROVIDER_PORTS,"provider_implemented":False,
        "qsys_generated_review_required":True,"physical_access_allowed":False,"fit_allowed":False},indent=2,sort_keys=True)+"\n")
    print("PASS candidate board shell; independent authority provider deliberately unresolved; no fit or programming permission")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination",type=Path);a=p.parse_args();derive(a.destination)

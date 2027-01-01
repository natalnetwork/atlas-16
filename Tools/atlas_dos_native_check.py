"""DOS1f4a: privately checked publication preflight, not a read grant.

Native RAM3521=4 / marker4 means checked, not READY or a valid lease.
The distinct one-use marker3 is requested by the pinned functional host
at real completed shell output; no ordinary hot KEY_POLL path change.
"""
from atlas_dos_revoke_compact import components
from atlas_dos_native_stage import build as prior,page_patch,LEASE_MARKER
from atlas_dos_snapshot import LOW_RELOCATION as R,CANDIDATE_LAYOUT as L,lease_check,point_index,bank_start,select,restore,crc_setup,crc_routine,WP
from atlas_dos_snapshot_integration import STATE,COUNT,EVENT,GATE_BUSY,SAVE_D,SAVE_PAGE,event_test,relocate
from atlas_dos_snapshot_reader import header_check
from atlas_dos_metadata import check_ne,branch_equal,label,jump,replace_once,move
from atlas_dos_owner import ACTIVE
from atlas_dos_file_integration import F
from atlas_instruction_image import sha,require_profile
from build_atlas_os_overlay_candidate import partition
BASE='1360f629e423bd072c05c8b24e4f55c980c9af55857070200944ac5c907a1ebf'
EVENT_ID=9
REQUEST=3
CHECKED=4

def preconditions():
    s=header_check()+relocate(lease_check()).replace(check_ne(LEASE_MARKER,1,'META_CORRUPT'),check_ne(LEASE_MARKER,REQUEST,'META_CORRUPT'))
    for addr,value in ((STATE,3),(L['MOUNTED'],0),(L['COUNT'],0),(155,1),(188,6),(44,8),(189,1),(43,0),(27,0),(33,0),(92,0),(F.STATE,0),(ACTIVE,0)):
        s+=check_ne(addr,value,'META_CORRUPT')
    s+=f'@31\nD=M-1\n@META_CORRUPT\nD;JEQ\n'
    s+=branch_equal(COUNT,245,'META_CORRUPT')+branch_equal(COUNT,47,'META_CORRUPT')
    return s+f'@{COUNT}\nD=M\n@META_CORRUPT\nD;JLT\n@256\nD=D-A\n@META_CORRUPT\nD;JGT\n'

def page_check():
    # Entire bank is read only in this gate. Reuse the exact protected
    # selector readback/restore and CRC routine from the stage profile.
    s=label('DOS1D_PUBLISH_CHECK')+preconditions()
    s+=relocate('@296\nM=0\n'+label('PUBLISH_LOOP')+'@296\nD=M\n@3522\nD=D-M\n@PUBLISH_FINISH\nD;JEQ\n'+point_index()+bank_start()+select(WP)+'''
@294
D=M
@291
M=D
@430
D=A
@292
M=D
@16
D=A
@293
M=D
(PUBLISH_READ)
@291
A=M
D=M
@292
A=M
M=D
@291
M=M+1
@292
M=M+1
@293
MD=M-1
@PUBLISH_READ
D;JGT
'''+restore()+crc_setup('PUBLISH_CRC_DONE')+branch_equal(281,444,'META_CORRUPT')+branch_equal(282,445,'META_CORRUPT')+'@296\nM=M+1\n'+jump('PUBLISH_LOOP'))
    s+=label('PUBLISH_FINISH')+preconditions()+label('PUBLISH_COMMIT')
    # Consume request and publish proof state LAST. Never mounted/count
    # or legacy marker1/release2. All private readers still reject it.
    s+=f'@{CHECKED}\nD=A\n@{LEASE_MARKER}\nM=D\n@{STATE}\nM=D\n'+jump('DOS1D_RETURN')
    return s

def recheck_page():
    conditions=header_check()+relocate(lease_check()).replace(check_ne(LEASE_MARKER,1,'META_CORRUPT'),check_ne(LEASE_MARKER,5,'META_CORRUPT'))
    for addr,value in ((STATE,0),(L['MOUNTED'],0),(L['COUNT'],0),(155,5),(44,9),(189,1),(43,0),(27,0),(33,0),(92,1),(F.STATE,0),(ACTIVE,0)):
        conditions+=check_ne(addr,value,'META_CORRUPT')
    conditions+='@31\nD=M-1\n@META_CORRUPT\nD;JEQ\n'+branch_equal(245,47,'META_CORRUPT')+'@245\nD=M\n@META_CORRUPT\nD;JLT\n@256\nD=D-A\n@META_CORRUPT\nD;JGT\n'
    initial=conditions+check_ne(COUNT,0,'META_CORRUPT')+'@245\nD=M\n@3522\nM=D\n'
    final=conditions+branch_equal(COUNT,245,'META_CORRUPT')
    body=page_check()
    if body.count(preconditions())!=2:raise ValueError('recheck precondition anchor drift')
    body=body.replace(preconditions(),initial,1).replace(preconditions(),final,1)
    body=body.replace('PUBLISH','RECHECK').replace('@SNAP_CRC\n','@WIDE_CHECK_CRC\n')
    return replace_once(body,jump('DOS1D_RETURN'),jump('DOS1D_FROM_WIDE_CHECK'))

def build(source,*,profile=4,lookup_recheck=False,phase_isolation=False,owner_publish=False,cold_messages=False,crc_candidate=False,modal_candidate=False,scene_candidate=False,desktop_alert_font=None,direct_candidate=False,boot_mode_candidate=False,boot_banked_candidate=False,calc_client_candidate=False,file_gate_candidate=False,file_crc_candidate=False,file_async_candidate=False,file_dispatch_candidate=False,file_loader_banked_candidate=False,file_app_stage_candidate=False,file_scene_banked_candidate=False,file_app_begin_candidate=False,file_app_dispatch_candidate=False,file_app_dispatch_banked_candidate=False,file_app_save_candidate=False,file_app_stream_candidate=False,file_app_status_candidate=False,writer_identity_candidate=False,writer_capture_candidate=False,writer_wire_candidate=False,protected_desktop_menu_font=None,protected_terminal_modal=False,protected_gui_banked=False,protected_direct_launch=False,protected_app_errors=False,writer_damage_code_candidate=False,writer_render_identity_candidate=False,writer_render_frame_candidate=False,writer_marker_code_candidate=False,writer_marker_live_candidate=False,writer_storage_trial_candidate=False,writer_storage_commit_trial_candidate=False,writer_pair_live_trial_candidate=False,writer_predraw_fullproof_trial_candidate=False,writer_tail_blit_trial_candidate=False,writer_tail_guard_trial_candidate=False):
    require_profile(profile)
    if type(lookup_recheck) is not bool:raise ValueError("lookup recheck must be explicit boolean")
    if lookup_recheck and profile!=8:raise ValueError("lookup recheck requires explicit IR2")
    if type(phase_isolation) is not bool or phase_isolation and not lookup_recheck:raise ValueError("phase isolation requires explicit lookup recheck")
    if type(owner_publish) is not bool or owner_publish and not phase_isolation:raise ValueError("owner publication requires explicit phase isolation")
    if type(cold_messages) is not bool or cold_messages and not owner_publish:raise ValueError("cold messages require explicit owner publication")
    if type(crc_candidate) is not bool or crc_candidate and not cold_messages:raise ValueError('CRC candidate requires explicit cold IR2 owner profile')
    if type(modal_candidate) is not bool or modal_candidate and (not cold_messages or crc_candidate):raise ValueError('modal candidate requires explicit cold IR2 without optional CRC')
    if type(scene_candidate) is not bool or scene_candidate and not modal_candidate:raise ValueError('scene candidate requires explicit modal IR2')
    base,_,_,_,_=prior(source)
    if sha(base)!=BASE:raise ValueError('native stage profile drift')
    h,c,p,m=components(source);p=page_patch(p)
    if phase_isolation:
        from atlas_basic_dos_phase import protect_components
        h,c,p,m=protect_components(h,c,p,m,host_recheck=True)
    output=label('SHELL_OUTPUT_DONE')+'// Input during a response is not a FIFO. Drop those stale samples.\n@24\nD=M\n@156\nM=D\n@187\nM=M+1\n@155\nM=1\n@KEY_POLL\n0;JMP\n'
    h=replace_once(h,output,output.replace('@KEY_POLL\n','@DOS1D_CHECK_BOUNDARY\n'))
    # Existing successful event dispatches do not execute the new tests.
    c=replace_once(c,event_test(8,'DOS1D_RESUME_FILE')+jump('DOS1D_FATAL'),event_test(8,'DOS1D_RESUME_FILE')+event_test(EVENT_ID,'DOS1D_RESUME_PUBLISH')+jump('DOS1D_FATAL'))
    p=replace_once(p,event_test(8,'DOS1D_FILE')+jump('DOS1D_FATAL'),event_test(8,'DOS1D_FILE')+event_test(EVENT_ID,'DOS1D_PUBLISH_CHECK')+jump('DOS1D_FATAL'))
    c+=label('DOS1D_CHECK_BOUNDARY')+f'@{LEASE_MARKER}\nD=M\n@{REQUEST}\nD=D-A\n@KEY_POLL\nD;JNE\n'+f'@{SAVE_D}\nM=D\n@{GATE_BUSY}\nD=M\n@DOS1D_FATAL\nD;JNE\n@{EVENT_ID}\nD=A\n@{EVENT}\nM=D\n'+jump('DOS1D_ENTER')
    c+=label('DOS1D_RESUME_PUBLISH')+f'@{EVENT}\nM=0\n@{SAVE_PAGE}\nM=0\n@{GATE_BUSY}\nM=0\n@{SAVE_D}\nD=M\nM=0\n'+label('DOS1D_CHECK_RETURN')+jump('KEY_POLL')
    if profile==4:
        p+=page_check()
        return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
    # Explicit IR2 candidate: the cold check moves as one routine. CRC
    # uses a same-page indirect return, so duplicate its small body with
    # private labels rather than breaking the established page3 reader.
    # The existing page3 error/restore paths still run via checked
    # linker-generated common gates; successful completion also returns
    # through page3 so the original validated common return is unchanged.
    wide=replace_once(page_check(),'@SNAP_CRC\n','@WIDE_CHECK_CRC\n')
    wide=replace_once(wide,jump('DOS1D_RETURN'),jump('DOS1D_FROM_WIDE_CHECK'))
    if crc_candidate:
        # Opt-in alternate routine in BOTH privately linked pages. Retain
        # exact old software in the fallback and leave all proof checks.
        from atlas_crc32_optional import optional_crc_routine
        alternate=relocate(optional_crc_routine())
        p=replace_once(p,relocate(crc_routine()),alternate)
        wide+=alternate.replace('SNAP_CRC','WIDE_CHECK_CRC')
    else:
        wide+=relocate(crc_routine()).replace('SNAP_CRC','WIDE_CHECK_CRC')
    p+=label('DOS1D_FROM_WIDE_CHECK')+jump('DOS1D_RETURN')
    if lookup_recheck:
        # Only the actual parser's two completion tails are redirected.
        for status in (9,10):
            end=f'@{status}\nD=A\n@44\nM=D\n'+jump('CONSOLE_STEP')
            h=replace_once(h,end,end.replace('@CONSOLE_STEP\n','@DOS1D_LOOKUP_BOUNDARY\n'))
        c=replace_once(c,event_test(9,'DOS1D_RESUME_PUBLISH')+jump('DOS1D_FATAL'),event_test(9,'DOS1D_RESUME_PUBLISH')+event_test(10,'DOS1D_RESUME_RECHECK')+jump('DOS1D_FATAL'))
        p=replace_once(p,event_test(9,'DOS1D_PUBLISH_CHECK')+jump('DOS1D_FATAL'),event_test(9,'DOS1D_PUBLISH_CHECK')+event_test(10,'DOS1D_RECHECK_CHECK')+jump('DOS1D_FATAL'))
        c+=label('DOS1D_LOOKUP_BOUNDARY')+f'@{LEASE_MARKER}\nD=M\n@5\nD=D-A\n@CONSOLE_STEP\nD;JNE\n@{SAVE_D}\nM=D\n@{GATE_BUSY}\nD=M\n@DOS1D_FATAL\nD;JNE\n@10\nD=A\n@{EVENT}\nM=D\n'+jump('DOS1D_ENTER')
        c+=label('DOS1D_RESUME_RECHECK')+f'@{EVENT}\nM=0\n@{SAVE_PAGE}\nM=0\n@{GATE_BUSY}\nM=0\n@{SAVE_D}\nD=M\nM=0\n'+label('DOS1D_LOOKUP_RETURN')+jump('CONSOLE_STEP')
        wide+=recheck_page()
    if owner_publish:
        from atlas_dos_native_owner_publish import extend
        h,c,p,m,wide=extend(h,c,p,m,wide)
    if cold_messages:
        from atlas_cold_messages import transform
        h,c,wide=transform(h,c,wide)
    reserved=[label(f'IR2_RESERVED_{i}')+jump('FAIL') for i in (5,6,7)]
    if type(file_gate_candidate) is not bool or file_gate_candidate and (not cold_messages or crc_candidate or modal_candidate or scene_candidate or desktop_alert_font is not None or direct_candidate or boot_mode_candidate or boot_banked_candidate or calc_client_candidate):
        raise ValueError('file gate requires explicit cold owner profile without overlapping desktop phases')
    if file_gate_candidate:
        from atlas_dos_write_gate import extend,BASE as WRITE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=WRITE_BASE:raise ValueError('write gate predecessor image drift')
        c,reserved[0]=extend(h,c,p,m,wide,reserved)
    if type(file_crc_candidate) is not bool or file_crc_candidate and not file_gate_candidate:
        raise ValueError('reflected CRC requires explicit linked file gate profile')
    if file_crc_candidate:
        from atlas_dos_reflected_crc import transform,BASE as CRC_FILE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=CRC_FILE_BASE:raise ValueError('reflected file CRC predecessor drift')
        reserved[0]=transform(reserved[0])
    if type(file_async_candidate) is not bool or file_async_candidate and not file_crc_candidate:
        raise ValueError('asynchronous file wait requires explicit reflected CRC file profile')
    if file_async_candidate:
        from atlas_dos_async_wait import transform,BASE as ASYNC_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=ASYNC_BASE:raise ValueError('async wait predecessor drift')
        c,reserved[0]=transform(c,reserved[0])
    if type(file_dispatch_candidate) is not bool or file_dispatch_candidate and not file_async_candidate:
        raise ValueError('native file dispatcher requires explicit async profile')
    if file_dispatch_candidate:
        from atlas_dos_file_dispatch import transform,BASE as DISPATCH_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=DISPATCH_BASE:raise ValueError('file dispatcher predecessor drift')
        c,reserved[0]=transform(c,reserved[0])
    if type(file_loader_banked_candidate) is not bool or file_loader_banked_candidate and not file_dispatch_candidate:
        raise ValueError('banked ATX3 loader requires explicit dispatcher profile')
    if file_loader_banked_candidate:
        from atlas_atx3_loader_bank import transform,BASE as LOADER_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=LOADER_BASE:raise ValueError('ATX3 loader predecessor drift')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(file_app_stage_candidate) is not bool or file_app_stage_candidate and not file_loader_banked_candidate:
        raise ValueError('ATX3 stage requires explicit banked loader profile')
    if file_app_stage_candidate:
        from atlas_atx3_file_stage import transform,BASE as STAGE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=STAGE_BASE:raise ValueError('ATX3 stage predecessor drift')
        # Reserved local words must not be directly referenced in the
        # exact old runtime. They are phase-local to the explicit app gate.
        from hackasm import strip_line
        stage_words={'@'+str(a) for a in range(3640,3653)}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in stage_words for x in body.splitlines()):
                raise ValueError('ATX3 stage scratch collision')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(file_scene_banked_candidate) is not bool or file_scene_banked_candidate and not file_app_stage_candidate:
        raise ValueError('DOS scene banking requires explicit app stage profile')
    if file_scene_banked_candidate:
        from atlas_dos_scene_bank import transform,BASE as SCENE_FILE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=SCENE_FILE_BASE:raise ValueError('DOS scene predecessor drift')
        h,c,reserved[2]=transform(h,c,reserved[2])
    if type(file_app_begin_candidate) is not bool or file_app_begin_candidate and not file_scene_banked_candidate:
        raise ValueError('typed app BEGIN requires explicit DOS scene profile')
    if file_app_begin_candidate:
        from atlas_atx3_file_begin import transform,BASE as BEGIN_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=BEGIN_BASE:raise ValueError('typed app BEGIN predecessor drift')
        from hackasm import strip_line
        typed_words={'@'+str(a) for a in range(3653,3659)}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in typed_words for x in body.splitlines()):raise ValueError('typed app BEGIN scratch collision')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(file_app_dispatch_candidate) is not bool or file_app_dispatch_candidate and not file_app_begin_candidate:
        raise ValueError('native app dispatch requires explicit typed BEGIN')
    if file_app_dispatch_candidate:
        from atlas_atx3_file_begin_dispatch import transform,BASE as DISPATCH_APP_BASE,BWORDS,ECHO
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=DISPATCH_APP_BASE:raise ValueError('native app dispatch predecessor drift')
        from hackasm import strip_line
        private_words={'@'+str(a) for a in (*BWORDS,*range(ECHO,ECHO+8))}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in private_words for x in body.splitlines()):raise ValueError('app dispatch scratch/aperture collision')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(file_app_dispatch_banked_candidate) is not bool or file_app_dispatch_banked_candidate and not file_app_dispatch_candidate:
        raise ValueError('banked native app dispatch requires exact unbanked app dispatch')
    if file_app_dispatch_banked_candidate:
        from atlas_atx3_file_dispatch_bank import transform,BASE as BANK_APP_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=BANK_APP_BASE:raise ValueError('banked app dispatch predecessor drift')
        h,c,reserved[2]=transform(h,c,reserved[2])
    if type(file_app_save_candidate) is not bool or file_app_save_candidate and not file_app_dispatch_banked_candidate:
        raise ValueError('bounded app SAVE requires exact banked dispatch')
    if file_app_save_candidate:
        from atlas_atx3_file_save import transform,BASE as SAVE_APP_BASE,EXTRA
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=SAVE_APP_BASE:raise ValueError('bounded app SAVE predecessor drift')
        from hackasm import strip_line
        save_words={'@'+str(a) for a in EXTRA}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in save_words for x in body.splitlines()):raise ValueError('app SAVE scratch collision '+str([strip_line(x) for x in body.splitlines() if strip_line(x) in save_words]))
        h,c,reserved[1],reserved[2]=transform(h,c,reserved[1],reserved[2])
    if type(file_app_stream_candidate) is not bool or file_app_stream_candidate and not file_app_save_candidate:
        raise ValueError('native stream requires exact bounded SAVE')
    if file_app_stream_candidate:
        from atlas_atx3_file_stream import transform,BASE as STREAM_BASE,EXTRA
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=STREAM_BASE:raise ValueError('native stream predecessor drift')
        from hackasm import strip_line
        stream_words={'@'+str(a) for a in EXTRA}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in stream_words for x in body.splitlines()):raise ValueError('stream scratch collision '+str([strip_line(x) for x in body.splitlines() if strip_line(x) in stream_words]))
        h,c,reserved[1],reserved[2]=transform(h,c,reserved[1],reserved[2])
    if type(file_app_status_candidate) is not bool or file_app_status_candidate and not file_app_stream_candidate:
        raise ValueError('native status requires exact stream candidate')
    if file_app_status_candidate:
        from atlas_atx3_file_status import transform,BASE as STATUS_APP_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=STATUS_APP_BASE:raise ValueError('native status predecessor drift')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(writer_identity_candidate) is not bool or writer_identity_candidate and not file_app_status_candidate:
        raise ValueError('Writer exact identity requires explicit DOS2aa candidate')
    if writer_identity_candidate:
        from atlas_native_writer_gate import transform,BASE as WRITER_BASE,RESULT,BANK
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=WRITER_BASE:raise ValueError('Writer identity predecessor drift')
        from hackasm import strip_line
        private_words={'@'+str(a) for a in range(RESULT,BANK+1)}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in private_words for x in body.splitlines()):raise ValueError('Writer identity scratch collision')
        c,reserved[1]=transform(c,reserved[1])
    if type(writer_capture_candidate) is not bool or writer_capture_candidate and not writer_identity_candidate:
        raise ValueError('Writer cold capture requires explicit exact identity candidate')
    if writer_capture_candidate:
        from atlas_native_document_lease import transform,BASE as CAPTURE_BASE,VLO,POLHI
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=CAPTURE_BASE:raise ValueError('Writer cold capture predecessor drift')
        # The file-service profile explicitly excludes the modal phase.
        from hackasm import strip_line
        private_words={'@'+str(a) for a in (*range(3732,3735),*range(3738,3756),*range(VLO,POLHI+1))}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in private_words for x in body.splitlines()):raise ValueError('Writer cold capture scratch collision')
        h,c,reserved[0],reserved[1]=transform(h,c,reserved[0],reserved[1])
    if type(writer_wire_candidate) is not bool or writer_wire_candidate and not writer_capture_candidate:
        raise ValueError('Writer wire requires explicit cold capture candidate')
    if writer_wire_candidate:
        from atlas_native_document_sender import transform,BASE as WIRE_BASE,SCRATCH
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=WIRE_BASE:raise ValueError('Writer wire predecessor drift')
        from hackasm import strip_line
        private_words={'@'+str(a) for a in SCRATCH}
        for body in (h,c,p,m,wide,*reserved):
            if any(strip_line(x) in private_words for x in body.splitlines()):raise ValueError('Writer wire scratch collision')
        h,reserved[0]=transform(h,reserved[0])
    if modal_candidate:
        from atlas_modal_alert_link import extend,BASE as MODAL_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=MODAL_BASE:raise ValueError('modal predecessor image drift')
        h,c,reserved[0]=extend(h,c,p,m,wide)
    if scene_candidate:
        from atlas_desktop_scene_banked import transform
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!='0a2d36958d9f4fa05ca81c75d2ddaed6b5fdcddadd2a0af4b27fa20ac4a01715':raise ValueError('scene predecessor drift')
        h,c,reserved[1]=transform(h,c)
    if desktop_alert_font is not None:
        if not scene_candidate:raise ValueError('desktop alert requires explicit scene candidate')
        from atlas_desktop_missing_app import transform
        from atlas_graphics_font import import_font
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!='6cd1cf0b23a75426d6c7c6a63d7a427670e6dd19b61d0d76ffcd481df0fcc7ee':raise ValueError('desktop alert predecessor drift')
        h,c,reserved[2]=transform(h,c,import_font(desktop_alert_font))
    if direct_candidate:
        if desktop_alert_font is None:raise ValueError('direct launch requires explicit desktop alert candidate')
        from atlas_desktop_direct_launch import transform
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!='7bf7731a0f60d1bf059cd011f0ac6d82bcf45474b7669ede809091d692dbaa49':raise ValueError('direct launch predecessor drift')
        h,c,reserved[1],reserved[2]=transform(h,c,reserved[1],reserved[2],import_font(desktop_alert_font))
    if boot_mode_candidate:
        if not direct_candidate:raise ValueError('native boot mode requires explicit direct desktop candidate')
        from atlas_boot_mode_native import transform
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!='73badd7991615c4019be54310d2786335cecbe7d899ddcc2b38f598a3a8f13ab':raise ValueError('boot mode predecessor drift')
        h,c=transform(h,c)
    if type(boot_banked_candidate) is not bool:raise ValueError('boot banking must be explicit boolean')
    if boot_banked_candidate:
        if not boot_mode_candidate:raise ValueError('boot banking needs native boot mode')
        from atlas_boot_mode_banked import transform
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!='986856d25955f53785f5f2b689d0bc100432d83c77be3023fb2389c537682564':raise ValueError('boot bank predecessor drift')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(calc_client_candidate) is not bool:raise ValueError('Calc client envelope must be explicit boolean')
    if calc_client_candidate:
        if not boot_banked_candidate:raise ValueError('Calc envelope needs banked boot candidate')
        from atlas_aes_calc_client import transform
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!='1fcd0b93412359271ba75ba96e311f857517fbb0f1d6bc3f4a5226f3b05e659f':raise ValueError('Calc envelope predecessor drift')
        h,c,reserved[2]=transform(h,c,reserved[2])
    if protected_desktop_menu_font is not None:
        if not (writer_wire_candidate and file_gate_candidate) or any((modal_candidate,scene_candidate,direct_candidate,boot_mode_candidate,boot_banked_candidate,calc_client_candidate)):
            raise ValueError('protected desktop menu requires exact Document writer-wire profile')
        from atlas_protected_desktop_menu import transform,BASE as PROTECTED_MENU_BASE
        from atlas_graphics_font import import_font
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!=PROTECTED_MENU_BASE:raise ValueError('protected menu predecessor image drift')
        h,c,reserved[2]=transform(h,c,reserved[2],import_font(protected_desktop_menu_font))
    if type(protected_terminal_modal) is not bool or protected_terminal_modal and protected_desktop_menu_font is None:
        raise ValueError('protected terminal modal requires explicit protected menu experiment')
    if protected_terminal_modal:
        from atlas_protected_terminal_modal import transform,BASE as MODAL_TERMINAL_BASE,PHASE
        from atlas_graphics_font import import_font
        from hackasm import strip_line
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!=MODAL_TERMINAL_BASE:raise ValueError('protected terminal modal predecessor image drift')
        if any(strip_line(x)=='@'+str(PHASE) for s in (h,c,p,m,wide,*reserved) for x in s.splitlines()):
            raise ValueError('protected terminal modal phase scratch collision')
        h,c,reserved[2]=transform(h,c,reserved[2],import_font(protected_desktop_menu_font))
    if type(protected_gui_banked) is not bool or protected_gui_banked and not protected_terminal_modal:
        raise ValueError('protected GUI relocation requires explicit protected Terminal modal')
    if protected_gui_banked:
        from atlas_protected_gui_bank import transform,BASE as PROTECTED_GUI_BASE
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!=PROTECTED_GUI_BASE:raise ValueError('protected GUI relocation predecessor drift')
        h,c=transform(h,c,(p,m,wide,*reserved))
    if type(protected_direct_launch) is not bool or protected_direct_launch and not protected_gui_banked:
        raise ValueError('protected direct launch requires explicit banked GUI')
    if protected_direct_launch:
        from atlas_protected_direct_launch import transform,BASE as PD_BASE,ORIGIN
        from hackasm import strip_line
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!=PD_BASE:raise ValueError('protected direct launch predecessor drift')
        if any(strip_line(x)=='@'+str(ORIGIN) for src in (h,c,p,m,wide,*reserved) for x in src.splitlines()):
            raise ValueError('protected direct launch origin scratch collision')
        h,c=transform(h,c)
    if type(protected_app_errors) is not bool or protected_app_errors and not protected_direct_launch:
        raise ValueError('protected app errors requires direct launch experiment')
    if protected_app_errors:
        from atlas_protected_app_errors import transform,BASE as PE_BASE,KIND,REASON
        from atlas_graphics_font import import_font
        from hackasm import strip_line
        stage=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(stage[0])!=PE_BASE:raise ValueError('protected app error predecessor drift')
        if any(strip_line(x) in ('@'+str(KIND),'@'+str(REASON)) for src in (h,c,p,m,wide,*reserved) for x in src.splitlines()):
            raise ValueError('protected app error scratch collision')
        h,c,reserved[2]=transform(h,c,reserved[2],import_font(protected_desktop_menu_font))
    if type(writer_damage_code_candidate) is not bool or writer_damage_code_candidate and not protected_app_errors:
        raise ValueError('unreachable Writer damage helper candidate requires explicit protected app errors')
    if writer_damage_code_candidate:
        from atlas_writer_damage_overlay import append_unreachable,BASE_SHA as DAMAGE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=DAMAGE_BASE:raise ValueError('Writer damage code predecessor drift')
        wide=append_unreachable(wide)
    if type(writer_render_identity_candidate) is not bool or writer_render_identity_candidate and not writer_damage_code_candidate:
        raise ValueError('render identity requires explicit damage code candidate')
    if writer_render_identity_candidate:
        from atlas_writer_render_identity import transform,BASE as RENDER_ID_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=RENDER_ID_BASE:raise ValueError('render identity predecessor drift')
        h,c,reserved[1]=transform(h,c,reserved[1])
    if type(writer_render_frame_candidate) is not bool or writer_render_frame_candidate and not writer_render_identity_candidate:
        raise ValueError('render frame reader requires explicit render identity candidate')
    if writer_render_frame_candidate:
        from atlas_writer_render_frame import transform,BASE as RENDER_FRAME_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=RENDER_FRAME_BASE:raise ValueError('render frame predecessor drift')
        wide,reserved[1]=transform(wide,reserved[1])
    if type(writer_marker_code_candidate) is not bool or writer_marker_code_candidate and not writer_render_frame_candidate:
        raise ValueError('marker code requires explicit live read-only frame candidate')
    if writer_marker_code_candidate:
        from atlas_writer_marker_overlay import append_unreachable,BASE as MARKER_CODE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=MARKER_CODE_BASE:raise ValueError('marker code predecessor drift')
        m=append_unreachable(m)
    if type(writer_marker_live_candidate) is not bool or writer_marker_live_candidate and not writer_marker_code_candidate:
        raise ValueError('live marker requires explicit marker code candidate')
    if writer_marker_live_candidate:
        from atlas_writer_marker_live import transform,BASE as MARKER_LIVE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=MARKER_LIVE_BASE:raise ValueError('live marker predecessor drift')
        h,c,m=transform(h,c,m)
    if type(writer_storage_trial_candidate) is not bool or writer_storage_trial_candidate and not writer_marker_live_candidate:
        raise ValueError('synthetic storage trial requires explicit live marker candidate')
    if writer_storage_trial_candidate:
        from atlas_writer_storage_trial import transform,BASE as STORAGE_TRIAL_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=STORAGE_TRIAL_BASE:raise ValueError('synthetic storage trial predecessor drift')
        wide=transform(wide)
    if type(writer_storage_commit_trial_candidate) is not bool or writer_storage_commit_trial_candidate and not writer_storage_trial_candidate:
        raise ValueError('synthetic storage commit trial requires explicit capture trial')
    if writer_storage_commit_trial_candidate:
        from atlas_writer_storage_commit import transform,BASE as STORAGE_COMMIT_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=STORAGE_COMMIT_BASE:raise ValueError('synthetic commit trial predecessor drift')
        c,m,wide=transform(c,m,wide)
    if type(writer_pair_live_trial_candidate) is not bool or writer_pair_live_trial_candidate and not writer_storage_commit_trial_candidate:
        raise ValueError('synthetic pre-draw pair read requires explicit commit trial')
    if writer_pair_live_trial_candidate:
        from atlas_writer_receipt_pair_live import transform,BASE as PAIR_LIVE_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=PAIR_LIVE_BASE:raise ValueError('synthetic pair read predecessor drift')
        m=transform(m)
    if type(writer_predraw_fullproof_trial_candidate) is not bool or writer_predraw_fullproof_trial_candidate and not writer_pair_live_trial_candidate:
        raise ValueError('synthetic pre-draw current proof requires explicit pair read trial')
    if writer_predraw_fullproof_trial_candidate:
        from atlas_writer_predraw_fullproof import transform,BASE as PREDRAW_PROOF_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=PREDRAW_PROOF_BASE:raise ValueError('synthetic pre-draw proof predecessor drift')
        m,reserved[1]=transform(m,reserved[1])
    if type(writer_tail_blit_trial_candidate) is not bool or writer_tail_blit_trial_candidate and not writer_predraw_fullproof_trial_candidate:
        raise ValueError('synthetic tail blit requires current full pre-draw proof')
    if writer_tail_blit_trial_candidate:
        from atlas_writer_tail_blit import transform,BASE as TAIL_BLIT_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=TAIL_BLIT_BASE:raise ValueError('synthetic tail blit predecessor drift')
        c,m,wide=transform(c,m,wide)
    if type(writer_tail_guard_trial_candidate) is not bool or writer_tail_guard_trial_candidate and not writer_tail_blit_trial_candidate:
        raise ValueError('synthetic tail guard requires explicit tail blit trial')
    if writer_tail_guard_trial_candidate:
        from atlas_writer_tail_guard import transform,BASE as TAIL_GUARD_BASE
        predecessor=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[wide,*reserved])
        if sha(predecessor[0])!=TAIL_GUARD_BASE:raise ValueError('synthetic tail guard predecessor drift')
        m=transform(m)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,
                     profile=8,extra_pages=[wide,*reserved])

"""Shared test-only office SAVE/OPEN candidate in one linked native ROM.

No production memory allocation: all fixture staging/markers are
private and overlap integrated OS features. Existing shared sender
and restore transaction remain isolated from actual devices.
"""
from atlas_native_office_shared_sender import source as save,SHAPES,once
from atlas_native_office_restore import source as restore
from atlas_native_office_projection import check,equal,put,move,jump
def source(mutation=None):
    s=save()
    # Preserve isolated freeze/sender; explicitly reject its admission
    # while an import candidate is held or being consumed.
    if mutation!='drop-freeze-import':s=once(s,'(OFFICE_FREEZE)\n','(OFFICE_FREEZE)\n'+check(3786,0,'FREEZE_BUSY'))
    tag='@2805\nD=M\n@2802\nD=D-M\n@A3E_OK\nD;JEQ\n'
    s=once(s,tag,'@3786\nD=M\n@2\nD=D-A\n@IMPORT_COPY_SETUP\nD;JEQ\n'+tag)
    body=restore('sheet');body=body[body.index('(OFFICE_IMPORT)\n'):]
    # Busy leave projection and chunk untouched. No caller chooses a
    # source address or import profile/length from arbitrary values.
    g=check(3780,0,'IMPORT_BUSY')+check(3738,0,'IMPORT_BUSY')+check(3776,0,'IMPORT_BUSY')
    g+='@3765\nD=M-1\n@IMPORT_BUSY\nD;JEQ\n'
    if mutation!='drop-import-freeze':body=once(body,'(OFFICE_IMPORT)\n','(OFFICE_IMPORT)\n'+g)
    shape=''
    for i,n,size,instr in SHAPES:
        shape+=f'@3782\nD=M\n@{i}\nD=D-A\n@IMPORT_SHAPE_{i}\nD;JEQ\n'
    shape+=jump('IMPORT_DENIED')
    for i,n,size,instr in SHAPES:
        shape+=f'(IMPORT_SHAPE_{i})\n'+check(14756,instr,'IMPORT_DENIED')+check(14760,size-64,'IMPORT_DENIED')+put(3791,size)+jump('IMPORT_SHAPE_OK')
    shape+='(IMPORT_SHAPE_OK)\n'+equal(3787,3791,'IMPORT_DENIED')
    body=once(body,check(3787,130,'IMPORT_DENIED')+check(14756,1016,'IMPORT_DENIED')+check(14760,66,'IMPORT_DENIED'),shape)
    body=once(body,put(2820,130),move(3791,2820))
    # Shared stage is 149 words; clear all, including any unused tail.
    body=once(body,'@5630\nD=D-A\n@IMPORT_SCRUB_NEXT','@5649\nD=D-A\n@IMPORT_SCRUB_NEXT')
    body+='(IMPORT_BUSY)\n'+put(3788,3)+jump('RETURN')
    return s+body

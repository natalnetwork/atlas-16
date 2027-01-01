"""Required modern converter inputs and inventory preservation, including HIOF."""
import tempfile, hashlib
from pathlib import Path
from atlas_cv25_handoff_requirements import assess, ENTITY, REQUIRED
from atlas_document_v4_handoff_preflight import collect, review, PIN_NAMES, REV


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp); project = root/'project'; project.mkdir()
        pins = {}
        for name in PIN_NAMES:
            p = project/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'fixture')
            pins[name] = hashlib.sha256(b'fixture').hexdigest()
        gate = dict(revision=REV, physical_access_allowed=False, fit_success=True,pins=pins)
        folder = project/'hps_isw_handoff'/ENTITY; folder.mkdir(parents=True)
        for name in REQUIRED: (folder/name).write_bytes(b'fixture')
        a = assess(collect(project,gate,root/'missing.zip',False))
        assert a['hiof_count'] == 0 and not a['ready_for_converter_review']
        (folder/'device.hiof').write_bytes(b'fixture')
        z = root/'single.zip'; m = collect(project,gate,z,False); a = assess(review(z,gate))
        assert len(m['handoff_files']) == 7 and a['ready_for_converter_review'] and not a['boot_qualified'] and not a['physical_access_allowed']
        (folder/'extra.hiof').write_bytes(b'fixture')
        a = assess(collect(project,gate,root/'double.zip',False)); assert a['hiof_count'] == 2 and not a['ready_for_converter_review']
        (folder/'extra.hiof').unlink(); (folder/'emif.xml').unlink()
        a = assess(collect(project,gate,root/'noemif.zip',False)); assert a['missing'] == ['emif.xml'] and not a['ready_for_converter_review']
        (folder/'nested').mkdir(); (folder/'nested'/'emif.xml').write_bytes(b'fixture')
        a = assess(collect(project,gate,root/'nested.zip',False)); assert a['missing'] == ['emif.xml'] and not a['ready_for_converter_review']
    print('PASS 5 modern CV25 converter prerequisite scenarios; no boot permission')
if __name__ == '__main__': main()

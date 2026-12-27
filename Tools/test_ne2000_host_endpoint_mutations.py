#!/usr/bin/env python3
"""Prove the offline link acceptance suite rejects specific regressions.

All mutations are generated only in temporary directories. The production
reference and checkout are unchanged, and there is no network activity.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

TOOLS=Path(__file__).resolve().parent
MUTANTS={
    "rx_session":("not self.link_up or desc.key.session != self.session","not self.link_up",
                  "test_rx_abort_timeout_reset_sequence_and_exhaustion"),
    "tx_session":("and self._tx_key == key)","and self._tx_key.ticket == key.ticket)",
                  "test_tx_session_replay_same_ticket_and_guest_stop"),
    "early_completion":("if not self._tx_released or self.tx_blocked:","if self.tx_blocked:",
                        "test_tx_partial_capture_no_completion_and_immutable"),
    "early_release":("if self._tx_pos != len(self.nic.pending_tx[1]):","if False:",
                     "test_host_rejects_bad_tx_descriptor_and_never_uses_partial_frame"),
    "rx_index":("or msg.index != len(self._rx_bytes)","or False",
                "test_rx_last_wrong_type_and_full_duplicate"),
    "rx_ack":("if self._rx_result is None or self._rx_result.key != key:","if self._rx_result is None:",
              "test_rx_strict_envelope_and_no_mutation"),
    "rx_replay":("or desc.key.sequence <= self._rx_highwater","or False",
                 "test_rx_abort_timeout_reset_sequence_and_exhaustion"),
    "rx_partial_commit":("if self.rx_blocked or len(self._rx_bytes) != self._rx_desc.length:",
                         "if self.rx_blocked:","test_rx_byte_backpressure_and_timeout_phase"),
    "retry_sink":("if not self.port.link_up or self._tx_faulted:","if not self.port.link_up:",
                  "test_tx_sink_contract_violation_never_retries"),
    "timeout_phase":("if (len(self._rx_bytes) == self._rx_desc.length) != complete:","if False:",
                     "test_rx_byte_backpressure_and_timeout_phase"),
    "disconnect_reset":("self._link_up = False\n        self._reset_transport()",
                        "self._link_up = False\n        self.nic.reset()\n        self._reset_transport()",
                        "test_link_loss_requires_fresh_session_and_drops_both_directions"),
    "drop_pending_completion":('if outcome != "busy":\n                self._clear_tx()',
                               "if True:\n                self._clear_tx()",
                               "test_tx_partial_capture_no_completion_and_immutable"),
}

def main():
    source=(TOOLS/"atlas_ne2000_host_endpoint.py").read_text()
    tests=(TOOLS/"test_ne2000_host_endpoint.py").read_bytes()
    for name,(old,new,expected) in MUTANTS.items():
        if source.count(old)!=1:
            raise ValueError(f"{name}: mutation target missing or ambiguous")
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"atlas_ne2000_host_endpoint.py").write_text(source.replace(old,new))
            (d/"test.py").write_bytes(tests)
            run=subprocess.run([sys.executable,str(d/"test.py")],capture_output=True,
                               env={**os.environ,"PYTHONPATH":str(TOOLS)},text=True,timeout=20)
            failures=[line for line in run.stderr.splitlines() if
                      line.startswith(("FAIL:","ERROR:"))]
            if run.returncode==0 or not any(expected in line for line in failures):
                raise AssertionError(f"{name}: not rejected by expected test\n{run.stderr}")
            print(f"REJECTED {name}: {expected}")
    print(f"PASS {len(MUTANTS)} deliberate host-link regressions rejected")

if __name__=="__main__":
    main()

# AppStateC1 – typed offline native application state codec

Portable HPS-side C reference for the already tested Sheet 0.1
and AtlasDB 0.1/0.2 models. It receives immutable caller-provided
executable bytes and a coherent committed state byte image;
it does not read physical RAM, choose addresses, acquire a
snapshot, authenticate the caller, use MMIO, mount media or
save files. The caller must establish a trusted capture
boundary. Exact SHA-256 of executable bytes selects one
whitelisted model layout, not snapshot provenance.

`atlas_app_state_encode` uses bytewise little-endian reads:
64 local words then exact profile heap; literal pool checked
at its exact offset. No arbitrary image or data length. Uses
EVP SHA-256, same checked digest method as existing file
services. Sheet decoder independently validates V/F/L/R,
bounded nine-pass dependency evaluation, literal/formula
ranges and all resolved/pending and cached values. Stale
unresolved numbers are excluded from the canonical ASH1
62-byte output. DB decoder validates three parent/child slots,
signed value, canonical empty state and required FK parent,
outputs canonical ADB1 26-byte image. No scratch words or
raw state in output. Both binary formats byte-identical to
the independent Python models.

Return value has code/kind/length, reserved zero, fixed
62-byte buffer cleared on every error; no output pointer
aliasing or partial publication. Input buffers are never
modified. No allocation in typed decoder (EVP internally
manages its own digest operation).

## Evidence

The same portable C source compiles under host x86 and ARMv7
Cortex-A9; actual QEMU user-mode execution of the ARM binary
uses the existing ARM OpenSSL library. Exact host and ARM
result lines match the independent Python encode/decode
oracle: 2,391 actual-native-derived and synthetic state cases,
921 canonical outputs and 1,470 rejected. On all failures
kind, length, reserved and payload zero; all successful padding
zero. Includes actual native Sheet/DB/DB2 active-bank state,
graph cycles, valid zero, altered code/layout/pool/status/
cache, dangling FK, canonical absence, random typed models
and separately mutated snapshots. Six compiling C variants
admitting invalid input are detected independently (code hash,
pool, status, cache, FK parent, absent child bytes).

No measured physical HPS performance or RAM capture claim.
Reproduce with Tools/test_atlas_app_state_codec.py and
Tools/test_atlas_app_state_codec_mutations.py; cross arguments
are the ARM cross GCC root, ARM OpenSSL root and qemu-arm
executable. Guest file command, authenticated lifetime and
physical acceptance remain separate.

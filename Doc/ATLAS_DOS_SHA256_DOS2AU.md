# DOS2au: dynamic document digest experiment

A live document cannot be saved using the precomputed expected SHA-256 of
a fixed test fixture. This milestone isolates and tests the message-layer
hashing mechanism; it deliberately does not install an authorization-
sensitive DMA master or alter the pinned ROM loader.

- Contract and cost breakdown: [Spec](../Spec/atlas_sha256_stream_v1.md).
- [Actual stream RTL](../Hardware/atlas_sha256_stream.sv) and
  [independent oracle suite](../Tools/test_atlas_sha256_stream.py).
- [Mapped resource and external-behavior runner](../Tools/profile_atlas_sha256_stream.py).
- CPU-only reference for a later actual HPS timing experiment:
  `cc -O2 -Wall -Wextra -Werror -std=c11 Tools/benchmark_atlas_sha256_evp.c -lcrypto -o atlas-sha-bench && ./atlas-sha-bench`.
  Requires OpenSSL development headers/libs; does not need root, FPGA access
  or a media device, and does not change any files beyond the new executable.
  Timings belong only to the actual computer running it.

No change to the public file-operation descriptor or guest-visible register
map; a hash result alone grants no permission to fetch or persist data.

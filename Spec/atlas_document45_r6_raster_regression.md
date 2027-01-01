# Document45 R6 — integrated raster regression

**Status: logical regression passed; physical fit/coverage and board acceptance pending.**

Run from repository root with the recorded Icarus toolchain:

```bash
python Tools/test_atlas_854_ddr_pipeline.py --shared --real-sprites --outdir /tmp/atlas-r6-raster --jobs 2
```

The test uses the actual native shared text/graphics selector, 854×480 row
prefetch and 720p raster, sprite DMA/cache/compositor, concurrent Blitter,
CPU and PCM workloads, and a modeled variable-latency DDR service.
Both cases returned exit zero with identical pixel and row checks:

| DDR delay | Independent checks | Pixels | Misses | Row releases | Video requests | Video words | Blit operations | CPU operations | Sprite words | PCM words | Service latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 26,856,914 | 2,764,800 | 0 | 1,440 | 20,160 | 614,880 | 57,326 | 56,653 | 6,144 | 9,628 | 6–12 |
| 14 | 26,856,914 | 2,764,800 | 0 | 1,440 | 20,160 | 614,880 | 25,909 | 25,266 | 6,144 | 9,628 | 16–22 |

Each case: 921,600 blank, 921,600 text and 921,600 graphics pixels;
13,803 real sprite shared-bus hits. Total 53,713,828 checks and 5,529,600 pixels.
No physical DDR bandwidth, FPGA clock closure or board acceptance is
inferred from this logical test. The R6 fit-only kit retains existing 45
MHz system/74.242424 MHz pixel clocks, all nine bounded bundled-data timing
groups and the independent post-fit verification gate.

# blood-wave benchmark results

Every tool reads the same WAV file from the page cache and writes a 2000-pixel waveform to a file. blood-wave and the Python scripts write min/max JSON; their peaks were compared value by value (`ok` = identical to blood-wave). ffmpeg's showwavespic draws a 2000×200 PNG instead, so it does different work and only its image size was checked. audiowaveform and numpy aren't installed and weren't measured. Peak RSS includes the whole process.

On 1 h stereo, 1021 of 4000 audioop values differ from blood-wave's by exactly 1: audioop.tomono rounds the channel average toward minus infinity, blood-wave toward zero (like integer division in C). The check allows ±1 there and nowhere else.


## Environment

- **date_utc**: 2026-12-25T10:00:24Z
- **load_average_1_5_15min**: 13.16 11.69 10.83
- **os**: Darwin 27.0.0 arm64
- **python**: 3.9.6
- **blood**: blood 0.0.22 (#609f4152, store vintage #97d9c993)
- **cpu**: Apple M5
- **cores**: 10
- **ram_bytes**: 34359738368
- **ffmpeg**: ffmpeg version 9.0.2 Copyright (c) 2000-2026 the FFmpeg developers

## Results


#### 1 min mono, 16-bit 44.1 kHz (5 MB), 2000 pixels

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-wave (all cores) | 5.3 ms | 5.0 ms–6.3 ms | 4.4 ms | 3.8 MB | 1.00× | ok |
| blood-wave (1 thread) | 5.6 ms | 5.2 ms–7.7 ms | 4.1 ms | 3.5 MB | 1.05× | ok |
| python wave + audioop | 25.7 ms | 24.3 ms–31.0 ms | 23.3 ms | 10.1 MB | 4.84× | ok |
| python pure | 77.3 ms | 75.1 ms–85.3 ms | 74.3 ms | 10.1 MB | 14.58× | ok |
| ffmpeg showwavespic (PNG) | 45.3 ms | 42.9 ms–50.9 ms | 46.6 ms | 25.0 MB | 8.54× | ok |

#### 1 h mono, 16-bit 44.1 kHz (318 MB), 2000 pixels

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-wave (all cores) | 31.8 ms | 29.8 ms–41.9 ms | 167.9 ms | 10.2 MB | 1.00× | ok |
| blood-wave (1 thread) | 116.7 ms | 114.0 ms–139.5 ms | 112.7 ms | 3.7 MB | 3.67× | ok |
| python wave + audioop | 129.7 ms | 126.6 ms–176.7 ms | 125.1 ms | 10.7 MB | 4.08× | ok |
| python pure | 4.19 s | 3.97 s–8.83 s | 4.05 s | 17.9 MB | 131.68× | ok |
| ffmpeg showwavespic (PNG) | 416.7 ms | 370.3 ms–516.8 ms | 572.4 ms | 357.6 MB | 13.10× | ok |

#### 10 h mono, 16-bit 44.1 kHz (3,175 MB), 2000 pixels

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-wave (all cores) | 297.0 ms | 294.4 ms–356.5 ms | 1.68 s | 10.0 MB | 1.00× | ok |
| blood-wave (1 thread) | 1.18 s | 1.16 s–1.25 s | 1.15 s | 3.4 MB | 3.99× | ok |
| python wave + audioop | 1.12 s | 1.06 s–1.20 s | 1.08 s | 16.0 MB | 3.78× | ok |
| ffmpeg showwavespic (PNG) | 5.32 s | 3.56 s–6.86 s | 6.52 s | 3390.4 MB | 17.90× | ok |

#### 1 h stereo, 16-bit 44.1 kHz (635 MB), 2000 pixels

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-wave (all cores) | 76.8 ms | 71.0 ms–261.2 ms | 352.4 ms | 9.0 MB | 1.00× | ok |
| blood-wave (1 thread) | 258.6 ms | 242.8 ms–700.9 ms | 248.2 ms | 3.7 MB | 3.37× | ok |
| python wave + audioop | 301.0 ms | 277.7 ms–807.6 ms | 292.3 ms | 11.1 MB | 3.92× | ok |
| ffmpeg showwavespic (PNG) | 541.3 ms | 491.1 ms–740.1 ms | 730.8 ms | 662.0 MB | 7.05× | ok |

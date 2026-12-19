### prose (19,946 bytes, sha256 22b406fcc84d...)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip | 8,966 | 3.596 | 2.22 | sha ok | 0.02 | - |
| xz | 8,708 | 3.493 | 2.29 | sha ok | 0.07 | - |
| zstd | 8,604 | 3.451 | 2.32 | sha ok | 0.08 | - |
| **JUWEL-zip** | **4,153** | **1.666** | **4.80** | sha ok | 1524 (cpu 862) | 1011 (cpu 874) |
| JUWEL-zip + model (89,472,380 B) | 89,476,533 | 35887.5 | 0.000223 | - | - | - |

JUWEL-zip vs xz: +52.3% bytes saved; peak RSS compress 258 MB / decompress 270 MB; gap: measured 1.6657, ideal model 1.6598 (vocab 1.6598), coding+header overhead 0.0059, eval protocol on this file 1.7182, light eval stream_3 1.7913.

### code (19,994 bytes, sha256 dd7e73ae6c97...)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip | 4,492 | 1.797 | 4.45 | sha ok | 0.02 | - |
| xz | 4,432 | 1.773 | 4.51 | sha ok | 0.03 | - |
| zstd | 4,358 | 1.744 | 4.59 | sha ok | 0.05 | - |
| **JUWEL-zip** | **2,845** | **1.138** | **7.03** | sha ok | 840 (cpu 869) | 379 (cpu 504) |
| JUWEL-zip + model (89,472,380 B) | 89,475,225 | 35800.8 | 0.000223 | - | - | - |

JUWEL-zip vs xz: +35.8% bytes saved; peak RSS compress 258 MB / decompress 307 MB; gap: measured 1.1383, ideal model 1.1326 (vocab 1.1326), coding+header overhead 0.0058, eval protocol on this file 1.2656, light eval stream_5 1.0334.

### technical (19,962 bytes, sha256 0e515941a94e...)

| method | bytes | bits/byte | ratio | round trip | compress s | decompress s |
|---|---:|---:|---:|---|---:|---:|
| gzip | 7,208 | 2.889 | 2.77 | sha ok | 0.03 | - |
| xz | 6,860 | 2.749 | 2.91 | sha ok | 0.05 | - |
| zstd | 6,930 | 2.777 | 2.88 | sha ok | 0.06 | - |
| **JUWEL-zip** | **3,279** | **1.314** | **6.09** | sha ok | 431 (cpu 488) | 392 (cpu 489) |
| JUWEL-zip + model (89,472,380 B) | 89,475,659 | 35858.4 | 0.000223 | - | - | - |

JUWEL-zip vs xz: +52.2% bytes saved; peak RSS compress 306 MB / decompress 305 MB; gap: measured 1.3141, ideal model 1.3085 (vocab 1.3085), coding+header overhead 0.0056, eval protocol on this file 1.4222, light eval stream_4 1.4601.


| case | base p50 CPU ms, 3 alternating sessions (median) | pooled p50 CPU ms, 3 alternating sessions (median) | delta of medians | base noise band (p50 spread, 6 base sessions) | clears band? | kernel p50 ms base -> pooled (medians) | RSS MiB base -> pooled |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 3.5 / 3.0 / 3.0 (3.0) | 4.3 / 3.1 / 3.1 (3.1) | +0.1 ms (+3.3%, slower) | 0.5 ms | no (inside noise) | 0.1 -> 0.1 (+0.0%) | 7.1 -> 7.1 |
| ints-n10000 | 4.5 / 4.0 / 4.1 (4.1) | 5.0 / 4.1 / 4.0 (4.1) | +0.0 ms (+0.0%, slower) | 0.8 ms | no (inside noise) | 0.8 -> 0.8 (+0.0%) | 7.9 -> 7.8 |
| ints-n100000 | 14.8 / 14.3 / 14.3 (14.3) | 14.4 / 14.8 / 14.3 (14.4) | +0.1 ms (+0.7%, slower) | 0.5 ms | no (inside noise) | 8.1 -> 8.1 (+0.0%) | 16.6 -> 16.5 |
| lists-n1000 | 3.8 / 3.4 / 3.4 (3.4) | 4.0 / 3.5 / 3.3 (3.5) | +0.1 ms (+2.9%, slower) | 0.4 ms | no (inside noise) | 0.3 -> 0.3 (+0.0%) | 7.7 -> 7.6 |
| lists-n10000 | 6.5 / 6.0 / 6.1 (6.1) | 5.9 / 6.1 / 5.7 (5.9) | -0.2 ms (-3.3%, faster) | 0.5 ms | no (inside noise) | 2.5 -> 2.3 (-8.0%) | 9.2 -> 9.2 |
| lists-n100000 | 32.7 / 31.8 / 31.8 (31.8) | 29.3 / 30.3 / 29.0 (29.3) | -2.5 ms (-7.9%, faster) | 1.0 ms | yes | 25.2 -> 22.6 (-10.3%) | 21.5 -> 21.7 |
| text-n1000 | 8.6 / 8.4 / 8.3 (8.4) | 8.2 / 8.3 / 7.8 (8.2) | -0.2 ms (-2.4%, faster) | 0.4 ms | no (inside noise) | 4.4 -> 3.8 (-13.6%) | 8.9 -> 8.7 |
| text-n10000 | 51.5 / 51.5 / 51.3 (51.5) | 45.8 / 46.7 / 45.5 (45.8) | -5.7 ms (-11.1%, faster) | 1.4 ms | yes | 43.7 -> 38.0 (-13.0%) | 12.3 -> 12.2 |
| text-n100000 | 479.2 / 476.6 / 475.5 (476.6) | 429.3 / 429.2 / 416.6 (429.2) | -47.4 ms (-9.9%, faster) | 7.3 ms | yes | 433.4 -> 383.6 (-11.5%) | 47.0 -> 46.8 |

First (non-alternating) sessions, p50 CPU ms, for the record: base.txt vs new.txt (new.txt is the first pooled build, before the strong_count fast path):
- ints-n1000: base 3.0 / 3.4 / 3.3; first pooled build 3.2 / 3.3 / 4.2
- ints-n10000: base 3.7 / 4.3 / 4.3; first pooled build 3.8 / 4.4 / 6.4
- ints-n100000: base 14.3 / 14.5 / 14.7; first pooled build 15.3 / 15.1 / 16.4
- lists-n1000: base 3.6 / 3.7 / 3.7; first pooled build 4.0 / 4.4 / 3.6
- lists-n10000: base 6.1 / 6.3 / 6.4; first pooled build 5.8 / 6.6 / 5.6
- lists-n100000: base 31.7 / 32.2 / 32.3; first pooled build 28.8 / 29.2 / 29.2
- text-n1000: base 8.4 / 8.7 / 8.7; first pooled build 7.5 / 7.6 / 7.5
- text-n10000: base 51.1 / 52.0 / 52.5; first pooled build 44.6 / 45.0 / 45.7
- text-n100000: base 480.6 / 482.8 / 482.3; first pooled build 415.7 / 420.0 / 427.5

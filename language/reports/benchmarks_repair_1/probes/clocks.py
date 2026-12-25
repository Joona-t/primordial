import time, resource, os, sys
def ru():
    r = resource.getrusage(resource.RUSAGE_SELF); return r.ru_utime + r.ru_stime
r0, c0, w0 = ru(), time.clock_gettime(time.CLOCK_PROCESS_CPUTIME_ID), time.perf_counter()
print("at start: rusage=%.6f  CLOCK_PROCESS_CPUTIME_ID=%.6f  (python already ran %d ms of startup)" % (r0, c0, 0))
for busy in (0.05, 0.5):
    r1, c1, w1 = ru(), time.clock_gettime(time.CLOCK_PROCESS_CPUTIME_ID), time.perf_counter()
    t = time.perf_counter(); x = 0
    while time.perf_counter() - t < busy: x += 1
    r2, c2, w2 = ru(), time.clock_gettime(time.CLOCK_PROCESS_CPUTIME_ID), time.perf_counter()
    print("busy %.2fs: rusage delta=%.6f  clock delta=%.6f  wall delta=%.6f  ratio clock/rusage=%.3f" % (busy, r2-r1, c2-c1, w2-w1, (c2-c1)/(r2-r1)))
# resolution probe
vals=set(); t=time.perf_counter()
while time.perf_counter()-t<0.02: vals.add(time.clock_gettime(time.CLOCK_PROCESS_CPUTIME_ID))
d=sorted(vals); print("clock distinct values in 20ms:", len(d), "min step=%.9f" % min(b-a for a,b in zip(d,d[1:])))
vals=set(); t=time.perf_counter()
while time.perf_counter()-t<0.02: vals.add(ru())
d=sorted(vals); print("rusage distinct values in 20ms:", len(d), "min step=%.9f" % min(b-a for a,b in zip(d,d[1:])))

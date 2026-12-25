import os, subprocess, sys, json
B="/private/tmp/benchmarks_repair_1/baseline-target/release/bench-text"; F="~/Documents/primordial/language/reports/benchmarks_r1/run-1/inputs/text-n100000.json"
for i in range(3):
    p = subprocess.Popen([B, "--json", "--input-file", F, "--timing"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    err = p.stderr.read(); _, st, ru = os.wait4(p.pid, 0)
    t = json.loads(err.decode().strip().splitlines()[-1])["timing"]
    print("wait4 cpu=%.6f (u %.6f s %.6f)  in-process startup+kernel=%.6f (startup %.6f kernel %.6f)" % (ru.ru_utime+ru.ru_stime, ru.ru_utime, ru.ru_stime, t["startup_cpu_seconds"]+t["kernel_cpu_seconds"], t["startup_cpu_seconds"], t["kernel_cpu_seconds"]))

"""Windows battery telemetry for whole-machine, single-process MCE trials.

Run on battery with a stable background workload. Writes JSON lines to stdout.
No reading here is a hardware counter dedicated to the Python process.
"""
import ctypes
import json
from statistics import mean
from time import perf_counter, sleep

from micro_cognitive_engine.examples.compare_paths import probe


def battery():
    # SYSTEM_BATTERY_STATE via SystemBatteryState (5).
    data = (ctypes.c_uint32 * 8)()
    status = ctypes.WinDLL("PowrProf").CallNtPowerInformation(
        5, None, 0, ctypes.byref(data), ctypes.sizeof(data))
    online, present, charging, discharging = bytes(data)[:4]
    rate = abs(ctypes.c_int32(data[4]).value)
    if (status or online or not present or charging or not discharging
            or not 0 < data[3] <= data[2] < 0xffffffff or rate in (0, 1, 2**31)):
        raise RuntimeError("Need valid discharging battery telemetry")
    if data[3] / data[2] < .2:
        raise RuntimeError("Battery below 20%")
    return rate / 1000, data[3]


def window(load: bool, seconds: int = 30, warmup: int = 8):
    samples = []
    count = 0
    start = perf_counter()
    for i in range(warmup + seconds + 1):
        deadline = start + i
        while (remaining := deadline - perf_counter()) > 0:
            if load:
                selected, _ = probe(count % 25, count % 2, bool(count % 4 < 2))
                if selected is None:
                    raise RuntimeError("Missing exploratory trial")
                count += 1
            else:
                sleep(remaining)
        watts, capacity = battery()
        if i == warmup:
            count = 0
        if i >= warmup:
            samples.append((round(perf_counter() - start, 4), watts, capacity))
    elapsed = samples[-1][0] - samples[0][0]
    joules = sum((b[0]-a[0])*(a[1]+b[1])/2 for a,b in zip(samples,samples[1:]))
    result = dict(load=load, cycles=count, seconds=elapsed, watts=joules/elapsed,
                  joules=joules, capacity_delta_mWh=samples[0][2]-samples[-1][2],
                  samples=samples)
    print(json.dumps(result), flush=True)
    return result


def main():
    rows = [window(load) for load in (False, True, False, True, False)]
    estimates = []
    for i in (1, 3):
        baseline = mean(rows[j]["watts"] for j in (i-1, i+1))
        estimates.append((rows[i]["watts"]-baseline)*rows[i]["seconds"]/rows[i]["cycles"])
    print(json.dumps(dict(signed_difference_j_per_cycle=estimates,
                          whole_system_j_per_cycle=sum(r["joules"] for r in rows if r["load"])
                          / sum(r["cycles"] for r in rows))), flush=True)


if __name__ == "__main__":
    main()

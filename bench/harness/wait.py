"""wait.py RUN...: block until these runs' agents finish and resources are healthy.

Prints one line. Exits 0 when all finished, 1 after nine minutes otherwise.
"""
import shutil, sys, time
import transcripts


def resources():
    mem = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable"))
    return mem / 1048576, shutil.disk_usage(".").free / 2**30


deadline = time.time() + 540
while True:
    found = transcripts.by_run()
    left = [r for r in sys.argv[1:] if not (r in found and transcripts.finished(found[r][-1]))]
    mem, disk = resources()
    low = mem < 2 or disk < 20
    if (not left and not low) or time.time() > deadline:
        print("left=%s mem=%.1fG disk=%.0fG%s" % (left, mem, disk, " LOW: stop scaling" if low else ""))
        sys.exit(bool(left or low))
    time.sleep(2)

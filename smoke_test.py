"""Image smoke test (CI): ffmpeg supports what aecd needs and starts fast.

Run: docker run --rm --cpus 1 --entrypoint python3 <image> /app/smoke_test.py
"""
import subprocess
import sys
import time

# Must match the /aec.ts encoder in aecd.py.
ENCODER = [
    "ffmpeg", "-hide_banner", "-loglevel", "error",
    "-probesize", "32", "-analyzeduration", "0", "-fflags", "nobuffer",
    "-f", "s16le", "-ar", "16000", "-ac", "1", "-i", "-",
    "-c:a", "libopus", "-b:a", "48k", "-application", "voip", "-frame_duration", "20",
    "-f", "mpegts", "-muxdelay", "0", "-muxpreload", "0", "-flush_packets", "1", "-",
]
FIRST_OUTPUT_MAX_MS = 50  # static ffmpeg ~10 ms; Debian's ffmpeg ~100-300 ms


def listing(flag):
    return subprocess.run(["ffmpeg", "-hide_banner", flag], capture_output=True, text=True, check=True).stdout


def first_output_ms():
    t0 = time.monotonic()
    p = subprocess.Popen(ENCODER, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    p.stdin.write(b"\0" * 640 * 20)  # 20 x 20 ms of 16 kHz mono s16le
    p.stdin.flush()
    p.stdout.read(188)
    ms = (time.monotonic() - t0) * 1000
    p.kill()
    p.wait()
    return ms


def main():
    fails = []
    checks = [("-encoders", "libopus"), ("-muxers", "mpegts"), ("-demuxers", "rtsp"), ("-protocols", "tls")]
    for flag, name in checks:
        if not any(line.split()[1:2] == [name] or line.strip() == name for line in listing(flag).splitlines()):
            fails.append(f"ffmpeg {flag} lacks {name}")
    best = min(first_output_ms() for _ in range(5))
    print(f"encoder first output: {best:.0f} ms (max {FIRST_OUTPUT_MAX_MS})")
    if best > FIRST_OUTPUT_MAX_MS:
        fails.append(f"encoder first output {best:.0f} ms > {FIRST_OUTPUT_MAX_MS} ms")
    for f in fails:
        print("FAIL:", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
FROM debian:trixie-slim AS build
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends g++ pkg-config libwebrtc-audio-processing-dev >/dev/null
COPY aec3c.cc /src/
RUN g++ -O2 -std=c++17 -shared -fPIC /src/aec3c.cc -o /src/libaec3c.so $(pkg-config --cflags --libs webrtc-audio-processing-1)

# Static ffmpeg instead of Debian's: aecd starts two ffmpegs per listener and go2rtc can't
# answer the viewer's WebRTC offer until the encoder has output. Debian's ffmpeg loads ~210
# shared libraries (~250 ms to start on a 1-CPU container); the static one starts in a few ms.
FROM mwader/static-ffmpeg:7.1.1 AS ffmpeg

FROM debian:trixie-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends python3 python3-numpy python3-websockets libwebrtc-audio-processing-1-3 >/dev/null && rm -rf /var/lib/apt/lists/*
COPY --from=ffmpeg /ffmpeg /usr/local/bin/
COPY --from=build /src/libaec3c.so /usr/local/lib/
COPY aecd.py smoke_test.py /app/
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python3", "/app/aecd.py"]
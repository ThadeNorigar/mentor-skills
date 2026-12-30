# QEMU für die Test-VM des Spikes q62.29 (eigener Kernel, weil bubblewrap im rootless Docker auf Asgard nicht
# verschachtelt starten kann). Gepinnt: Grundabbild per Digest, Pakete per Version. Bauen:
#   docker build -t mentor-spike-qemu:q62.29 docs/research/2026-12-30-lesesperre-sandbox/vm
FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d
RUN apt-get update \
 && apt-get install -y --no-install-recommends qemu-system-x86=1:10.0.13+ds-0+deb13u1 \
    qemu-utils=1:10.0.13+ds-0+deb13u1 cloud-image-utils=0.33-1 \
 && rm -rf /var/lib/apt/lists/*

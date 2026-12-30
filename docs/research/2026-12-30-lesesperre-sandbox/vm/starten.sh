#!/bin/sh
# Startet die Test-VM des Spikes q62.29 im Wegwerf-Container (läuft im Container mentor-spike-qemu:q62.29).
# Eingebunden: /vm (Cache mit noble.img und spike-key.pub, beschreibbar), /spike (geteilter Ordner, nur lesbar).
# SSH zur VM: Port 2222 im Container, nach außen auf 127.0.0.1:2222.
set -e
cd /vm
[ -f disk.qcow2 ] || qemu-img create -q -f qcow2 -b noble.img -F qcow2 disk.qcow2 12G
sed "s|SCHLUESSEL|$(cat spike-key.pub)|" /vmcfg/user-data.yaml > user-data
printf 'instance-id: spike-q62-29\nlocal-hostname: spike\n' > meta-data
cloud-localds seed.img user-data meta-data
exec qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max -smp 4 -m 6144 -nographic \
  -drive file=disk.qcow2,if=virtio -drive file=seed.img,if=virtio,format=raw \
  -netdev user,id=n0,hostfwd=tcp::2222-:22 -device virtio-net-pci,netdev=n0 \
  -virtfs local,path=/spike,mount_tag=spike,security_model=none,readonly=on

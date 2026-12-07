# Inseego_UI development notes

- The connected hardware is an SDXLEMUR NVTL MBB V2 with 320x240 RGB666 LCD,
  /dev/fb0, and /dev/input/event2. Do not assume other Inseego models match it.
- Runtime source is src/demo.py, deployed as /data/inseego-screen-demo/demo.py.
  Keep the existing device directory and service names for compatibility.
- Device Python 3.8 uses only its standard library. Pillow is host-only.
- LCD presentation requires NVTL ioctl 0x9999 with four uint32 values:
  x, y, width, height. Both LCD and touch must be powered on after stock UI exits.
- Use inseego.ps1 and scripts/Device.ps1 for deployment. The old adbd may hide
  remote exit codes; verify shell markers, service state and payload hashes.
- Preserve the factory UI, exit/failure fallback, and permanent rollback path.
- A documentation/organization request does not authorize reboot or redeploy.
- Keep subscriptions, tokens, passwords, downloaded configs, private captures
  and backups out of Git and documentation. Do not add live credentials to tests.
- Diagnostic check_wifi.py changes actual Wi-Fi state; tap.py injects touch;
  check_nodes.py sends a probe. Do not treat them as read-only status checks.
- The old 8080/9090 authentication findings remain unresolved unless a later
  task explicitly fixes and verifies them. An official core hash is not a full
  firmware security audit.

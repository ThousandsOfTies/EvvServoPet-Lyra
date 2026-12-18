"""Run the shared ServoPet App against the pinned virtual PCA9685."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from embedded_workbench.linux_sim import build_devices, local_devices
from embedded_workbench.simulation import endpoint, healthy, until

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
APP = ROOT / PRODUCT["components"]["application"]
RUNTIME = ROOT / PRODUCT["components"]["tools"] / "targets/linux-device/runtime"
HARDWARE = (ROOT / PRODUCT["hardware"]["i2c"]).parent
OUTPUT = ROOT / "artifacts/evv/simulation"
CONTROL = OUTPUT / "gar-servoctl"
HEALTH = PRODUCT["evv"]["simulator"]["health_url"]


def build():
    # Use the App's existing native build recipe and stage the result separately from target artifacts.
    OUTPUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "make", "-C", str(APP), f"HOST_CC={os.environ.get('CC', 'cc')}",
        "host-build",
    ], check=True)
    source = APP / "build/host/gar-servoctl"
    subprocess.run(["install", "-m", "0755", str(source), str(CONTROL)], check=True)
    build_devices(RUNTIME, OUTPUT, HARDWARE)
    print(OUTPUT)


def run():
    if not CONTROL.is_file():
        raise ValueError("Build this Product with evv product build --for simulation first")
    with CONTROL.open("rb") as source:
        build_id = hashlib.file_digest(source, "sha256").hexdigest()
    with local_devices(runtime=RUNTIME, hardware=HARDWARE, binaries=OUTPUT, port=endpoint(HEALTH).port) as sim:
        sim.start_stubs()
        sim.launch([
            sys.executable, str(ROOT / PRODUCT["simulation"]["native_artifact"]["entrypoint"]),
        ], env={
            "EVV_PRODUCT_ROOT": str(ROOT),
            "EVV_SERVOCTL": str(CONTROL),
            "EVV_SERVO_STOP_FILE": str(sim.directory / "servo.stop"),
            "EVV_BUILD_ID": build_id,
        })
        until(lambda: healthy(HEALTH), children=sim.children)
        sim.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "run"))
    try:
        {"build": build, "run": run}[parser.parse_args().action]()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"ServoPet simulation: {error}")

"""Every board loads on the Raspberry Pis the provider targets.

Blinka picks its platform modules from the board it detects. Forcing Blinka's
board detection to a Pi 4 and a Pi 5 runs that path on any host, in an
environment without Blinka's Pi platform libraries (gpiod, the Pi PWM library).
Detection happens once per process, when Blinka is first imported, so each
identity runs in its own interpreter.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

PROBE = """
import json, sys, yaml
from anolis_provider_adafruit.provider import AdafruitProvider
with open(sys.argv[1]) as f:
    p = AdafruitProvider(yaml.safe_load(f))
p.start(10.0)
out = {}
for d in p.devices():
    h = p.device_health(d)
    out[d.id] = None if h is None else f"{h.state.name}: {h.message}"
print(json.dumps(out))
"""


@pytest.mark.parametrize(
    ("chip", "board"),
    [("BCM2XXX", "RASPBERRY_PI_4B"), ("BCM2712", "RASPBERRY_PI_5")],
    ids=["pi4", "pi5"],
)
def test_every_board_is_healthy_on_a_pi(chip: str, board: str) -> None:
    env = {**os.environ, "BLINKA_FORCECHIP": chip, "BLINKA_FORCEBOARD": board}
    proc = subprocess.run(
        [sys.executable, "-c", PROBE, str(REPO / "config" / "conformance.yaml")],
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr[-4000:]
    health = json.loads(proc.stdout.splitlines()[-1])
    assert health and all(h is None for h in health.values()), health


@pytest.mark.parametrize(
    ("chip", "board"),
    [("BCM2XXX", "RASPBERRY_PI_4B"), ("BCM2712", "RASPBERRY_PI_5")],
    ids=["pi4", "pi5"],
)
def test_neither_pi_platform_library_is_installed(chip: str, board: str) -> None:
    # The provider depends on neither gpiod nor the Pi PWM library: from
    # Blinka 10.3 every board loads on a Pi without them (Blinka 10.1 raised
    # for them when a driver imported digitalio or pwmio for type hints). This
    # environment has neither, so test_every_board_is_healthy_on_a_pi above
    # proves it; this test keeps that true.
    for distribution in ("gpiod", "Adafruit-Blinka-Raspberry-Pi-PWM"):
        with pytest.raises(importlib.metadata.PackageNotFoundError):
            importlib.metadata.version(distribution)

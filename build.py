from pathlib import Path
import hashlib
import importlib.metadata
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = "443df031c42ce3deb226ad5156934b1d4fc0f548"
REF = "95a7ded2c6e43e53f1cd26a15b699b51925ca1b1"


def checkout(folder, repo, commit):
    subprocess.run(["git", "init", "-q", folder], check=True)
    subprocess.run(["git", "fetch", "--depth=1", f"https://github.com/{repo}.git", commit],
                   cwd=folder, check=True)
    subprocess.run(["git", "checkout", "-q", "--detach", commit], cwd=folder, check=True)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def validate(p, baseline):
    b = p.read_bytes()
    orig = baseline.read_bytes()
    require(hashlib.sha256(orig).hexdigest() == "a18d9c3e5592c8c6f7c59f19c4b30e7fd93b08d515cffb3c4a7b4e0093a71214", "base image")
    require(288 < len(b) <= 0x180000, "OTA slot")
    require(b[:4] == orig[:4] and b[8:24] == orig[8:24], "ESP32 header")
    require(b[32:36] == orig[32:36] and b[48:112] == orig[48:112] and b[144:176] == orig[144:176], "project and SDK")
    require(hashlib.sha256(b[:-32]).digest() == b[-32:], "image hash")
    pos, checksum = 24, 239
    for _ in range(b[1]):
        _, n = struct.unpack_from("<II", b, pos)
        pos += 8
        require(pos+n <= len(b)-33, "segment")
        for x in b[pos:pos+n]:
            checksum ^= x
        pos += n
    require((pos//16+1)*16 == len(b)-32 and checksum == b[-33], "checksum")
    for mark in (b"ss006_v1", b"Mi Home Re-pair", b"DAIKIN Fallback Hotspot", b"SS006"):
        require(mark in b, mark)
    return hashlib.sha256(b).hexdigest()


def main():
    os.chdir(ROOT)
    require(sys.argv[1:] in ([], ["--prepare"]), "usage: python build.py [--prepare]")
    if len(sys.argv) == 1:
        require(importlib.metadata.version("esphome") == "2026.11.0", "install requirements.txt")
    dest = ROOT / "out"
    require(not dest.exists(), "Rename or move the existing out directory first")
    with tempfile.TemporaryDirectory(prefix="ss006-") as work:
        os.chdir(work)
        checkout("base", "casatift/daikin-air-sensor", BASE)
        checkout("ref", "Van64-A/airm_daikin_ss006", REF)
        subprocess.run([sys.executable, "-X", "utf8", "ref/test/test_air_convert.py"], check=True)
        source = Path("base/miot-t3pro/esphome")
        fw = Path("fw")
        comp = fw/"components/miot_ss006"
        comp.mkdir(parents=True)
        for name in ("cm1106", "pm_auto"):
            shutil.copytree(source/"components"/name, fw/"components"/name)
        for name in ("air_convert.c", "air_convert.h"):
            shutil.copyfile(Path("ref/esp32/airm_daikin_ab/main")/name, comp/name)
        shutil.copyfile(ROOT/"air.h", comp/"air.h")
        shutil.copyfile(ROOT/"recovery.yaml", "recovery.yaml")
        subprocess.run([sys.executable, "-X", "utf8", ROOT/"port.py"], check=True)
        for name in ("LICENSE", "NOTICE.md"):
            shutil.copyfile(ROOT/name, fw/name)
        if len(sys.argv) == 1:
            subprocess.run([sys.executable, "-X", "utf8", "-m", "esphome", "compile",
                            "daikin-air-sensor.yaml"], cwd=fw, check=True)
            image, = (fw/".esphome/build").rglob("firmware.ota.bin")
            digest = validate(image, Path("base/firmware/ota/daikin-air-t3pro-v19.2-en.ota.bin"))
            dest.mkdir()
            ota = dest/"daikin-air-ss006-v19.2-r1.ota.bin"
            shutil.copyfile(image, ota)
            (dest/"SHA256SUMS.txt").write_text(f"{digest}  {ota.name}\n", encoding="ascii")
            print(ota, ota.stat().st_size, digest)
        shutil.copytree(fw, dest/"esphome", ignore=shutil.ignore_patterns(".esphome", "__pycache__", ".gitignore"))
        os.chdir(ROOT)


if __name__ == "__main__":
    main()

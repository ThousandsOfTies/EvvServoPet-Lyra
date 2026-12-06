#!/usr/bin/env python3
"""Offline composition checks for the Lyra Plus servo Product.

Retain the qualified SDK packaging hook; do not replace its runtime closure
with another Product's compiler recipe. No device operation occurs here.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inside(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or root not in path.parents or not path.exists():
        raise ValueError(f"Missing/invalid composition input: {relative}")
    return path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def hardware_binding(root=ROOT):
    root=Path(root).resolve()
    data=read(root/'product.json')
    tools=inside(root,data['components']['tools'])
    board=read(inside(root,data['components']['board'])/'board.json')
    sys.path.insert(0,str(tools/'composition'))
    from i2c_binding import derive
    return derive(root,data,board['target_id'])


def load(root=ROOT):
    root = Path(root).resolve()
    data = read(root / "product.json")
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported Product schema")
    components = {role: inside(root, data["components"][role]) for role in ("application", "tools", "board")}
    board = read(components["board"] / "board.json")
    profile = read(inside(components["board"], board["profiles"][data["board_profile"]]))
    if (board["id"], profile["board"], profile["architecture"], profile["abi"]) != (
        "lyra-plus", "lyra-plus", "armv7l", "gnueabihf"
    ):
        raise ValueError("This Product requires a Lyra Plus ARM hard-float profile")
    sys.path.insert(0, str(components['tools'] / 'composition'))
    from i2c_binding import derive
    binding = derive(root, data, board['target_id'])
    artifact = read(inside(root, data["deployment"]["manifest"]))
    app = read(components["application"] / "app.json")
    if not binding["target"] == artifact["target"] == board["target_id"] == "luckfox-rk3506":
        raise ValueError("Product/board/artifact target mismatch")
    if not binding["product"] == app["id"] == data["deployment"]["application_id"] == "gar-servo-pet":
        raise ValueError("Application identity mismatch")
    interfaces = binding["interfaces"]
    if len(interfaces) != 1 or interfaces[0]["kind"] != "i2c":
        raise ValueError("Expected one I2C interface")
    interface = interfaces[0]
    if interface['frequency_hz']!=100000 or interface['logic_voltage_v']!=3.3:
        raise ValueError('I2C frequency/voltage differs from existing qualified Product policy')
    # These are existing Product-qualified pins, not an expansion of the board
    # inventory. Until the board repo qualifies I2C, keep this limit explicit.
    if (interface["controller"], interface["bus"], interface["device"], interface["pins"]) != (
        "I2C1", 1, "/dev/i2c-1", {"SDA": "17:RM_IO11", "SCL": "19:RM_IO10"}
    ):
        raise ValueError("I2C binding differs from the existing Lyra servo wiring")
    with inside(root, data["hardware"]["i2c"]).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 1 or (int(rows[0]["bus"]), rows[0]["dev"], int(rows[0]["address"], 0)) != (
        interface["bus"], interface["device"], int(interface["address"], 0)
    ):
        raise ValueError("Runtime I2C CSV differs from physical binding")
    for relative in data["hardware"].values():
        if isinstance(relative,str): inside(root, relative)
        else:
            for key in ('components','connections','interfaces'): inside(root,relative[key])
    inside(root, 'scripts/target/package.sh')
    return {"product": data["id"], "board": board["id"], "profile": data["board_profile"],
            "architecture": profile["architecture"], "ok": True,
            "limitations": ["I2C is checked against existing Product wiring; not board-wide qualification",
                            "Native SDK closure uses a declared Product adapter; native simulation uses its declared snapshot builder"]}


def build_environment(root=ROOT, *, clean=False):
    root=Path(root).resolve()
    load(root)
    data=read(root/'product.json')
    application=inside(root,data['components']['application'])
    app=read(application/'app.json')
    runtime=app['runtime'];build=app['build']
    from i2c_binding import generate
    binding=root/'.gar/composition/i2c-binding.json' if clean else generate(root,data,'luckfox-rk3506')
    values={
        'GAR_PRODUCT_ID':app['id'],'GAR_TARGET':'luckfox-rk3506','GAR_TARGET_ARTIFACT_KIND':'ssh-app',
        'GAR_TARGET_ARTIFACT_MANIFEST':str(root/data['deployment']['manifest']),
        'GAR_TARGET_DEFAULT_CONFIG':str(root/'config/luckfox-rk3506.env.example'),
        'GAR_TARGET_LOCAL_CONFIG':str(root/'config/luckfox-rk3506.env'),
        'GAR_APP_ID':app['id'],'GAR_APP_MANIFEST':str(application/'app.json'),
        'GAR_APP_ROOT':str(application),'GAR_APP_BUILD_GOAL':build['goal'],
        'GAR_APP_BINARY':str(application/build['binary']),'GAR_APP_BINARY_NAME':build['artifact_name'],
        'GAR_APP_ENTRYPOINT':str(application/runtime['entrypoint']),
        'GAR_APP_ENTRYPOINT_NAME':runtime['entrypoint'],'GAR_APP_README':str(application/runtime['readme']),
        'GAR_APP_INSTALL_DIR':runtime['install_dir'],'GAR_HARDWARE_BINDING':str(binding),
    }
    for name,key in (('I2C','i2c'),('CONNECTIONS','connections'),('SERVO','servo_calibration')):
        values[f'GAR_APP_{name}_CONFIG_DEST']=runtime['configuration'][key]
        values[f'GAR_RUNTIME_{name}_CONFIG']=str(root/data['hardware'][key])
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("validate", "describe", "binding", "build-environment"))
    parser.add_argument('--clean',action='store_true')
    args=parser.parse_args()
    report=load()
    if args.action=='build-environment':
        print(json.dumps(build_environment(clean=args.clean)))
    elif args.action=='binding':
        data=read(ROOT/'product.json')
        from i2c_binding import generate
        print(generate(ROOT,data,'luckfox-rk3506'))
    else:print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f"Composition error: {error}") from error

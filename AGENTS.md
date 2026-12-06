# GarServoPet-Lyra Agent Rules

このリポジトリは `gar-servo-pet` applicationと `luckfox-rk3506` targetを固定した
Product rootです。別の物理targetを追加せず、別Product repositoryとして作成して
ください。Deployment dispatcherやtarget selectorを再導入しないでください。

## Ownership

`product.json` fixes the application/tools/board composition. Run
`python tools/product.py validate` for offline agreement. Board/OS facts belong
to `sources/board-lyra-plus`; existing SDK packaging remains in its current hook
until an equivalent shared backend has been verified.

- `sources/gar-servo-pet`: application behaviorとmotion logic
- `sources/gar-tools`: reusable target/simulation tooling
- `hardware`: Lyra版Product固有の配線、channel、校正
- `scripts/target`: Lyra版Product固有のpackageとboard hook
- `config/artifact.json`: このrepositoryだけが生成するGAR成果物契約

Product固有のhardware CSVや校正値を `sources/gar-tools/targets` に置かないで
ください。submodule変更は子repositoryで先にcommit・pushし、その後に親pointerを
更新します。生成artifactはcommitしません。

## Web simulator

For any GAR App simulator, read `sources/gar-tools/AGENTS.md`
before editing the panel. If the pinned copy lacks it, consult the latest
gar-tools guide; update the pin when using newer shared components. Build
reusable device UI and interactions as shared Web
Components in `sources/gar-tools/web-simulator/components/`; keep Product
mapping, bridge protocol, and commands in the Product adapter.

## Declared build recipes

GAR selects the pinned shared `composition/cli.py artifact` entry through
`build.recipes`. Product SDK/BSP/runtime-closure packaging remains an explicit
adapter under scripts/target; it is not a second artifact/lifecycle entry point.
`product-target-build.sh` is a compatibility forwarder only. Do not add build
logic there. Environment providers return JSON and validate the selected board;
clean must not compile or generate hardware bindings.

## Vagrant snapshot migration

The user authorized migration to the shared Vagrant project. Use the GAR-selected
Vagrant machine and the checksum snapshot lifecycle in simulation/VAGRANT.md.
Do not start, deploy to, or reconfigure the original hand-created Product VM.
The old dedicated-VM restriction above is superseded for this migration.
Build in GAR's Linux BuildEnvironment; never compile on the simulation host.
Keep physical target settings and tests separate; physical evaluation is excluded.

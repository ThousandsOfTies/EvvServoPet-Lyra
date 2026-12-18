# Vagrantによるシミュレータ

この製品は共通Vagrant projectの`servo-lyra`を使います。元の手動VirtualBox VMは残しています。
このPCの設定はGARの`.gar/vagrant-products/`で管理し、基盤は固定済みgar-toolsの共通Vagrantfileです。
公開パネルは`http://127.0.0.1:8767/`、VM内部のパネルはloopback 8080です。

```powershell
gar sim start host --workspace Local/GarServoPet-Lyra
gar sim build --workspace Local/GarServoPet-Lyra
gar sim deploy --workspace Local/GarServoPet-Lyra
gar sim start --workspace Local/GarServoPet-Lyra
gar sim diag --workspace Local/GarServoPet-Lyra --json
gar product run verify-simulation --workspace Local/GarServoPet-Lyra --json
gar sim stop --workspace Local/GarServoPet-Lyra
gar sim stop host --workspace Local/GarServoPet-Lyra
```

buildは選択したLinux BuildEnvironmentで実行します。Windowsで既存のnative builderを使う場合は
WSL経由で実行し、既定のbuild userはrootです。`EVV_WSL_BUILD_USER`で指定できます。
VMへソースを送ってcompileしません。simulation成果物のstagingは`artifacts/native-simulation/`で、
実機向けの既存`artifacts/from-codespace/`は保持します。deployとstartはbuildを暗黙に実行しません。

実機と同じCSV → 共通App → Linux GPIO/SPI/I2C → 仮想device → パネル、という経路です。
GPIOはgpio-sim、SPI/I2CはCUSEへ置き換えます。配線・校正CSVは共通です。
診断ではsnapshot全体のchecksum、service PIDとbuild ID、healthのPIDとbuild IDを照合します。
`verify-simulation`は仮想deviceだけを操作する製品固有の回帰検査です。
実機の電気・タイミング・力学、実音声・外部AIの相互接続は評価していません。

旧`tools/vm.py`または`simulation/vm.ps1`はGARへの互換用入口です。
`start`はhostと配置済みAppを起動、`build`・`deploy`はそれぞれ別操作、`stop`はAppとhostを停止します。
旧install.shやVM内buildを使わないでください。公開トンネルの旧publish操作は未移行です。現在は上記ローカルパネルを使います。

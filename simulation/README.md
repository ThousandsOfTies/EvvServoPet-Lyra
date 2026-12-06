> 現行の起動・配置は[Vagrantの手順](VAGRANT.md)を使います。以下の専用VM・VM内buildの記述は移行前の履歴です。

# VirtualBox simulation

専用 VM `gar-servopet-sim` の Ubuntu 24.04 上で、この製品の C プログラムを x86_64 向けにビルドします。CUSE の `/dev/i2c-1` が PCA9685 を仮想化し、レジスタ出力を GAR Web bridge 経由で既存パネルに表示します。

## この PC で使う

- パネル: <http://127.0.0.1:8767/>
- 起動: `powershell -File simulation/vm.ps1 start`
- 正常終了: `powershell -File simulation/vm.ps1 stop`
- ソース変更の反映・ビルド・テスト: `powershell -File simulation/vm.ps1 deploy`
- ログ: `powershell -File simulation/vm.ps1 logs`

上記は製品ルートで実行します。`start` は既に動作中なら再起動しません。VirtualBox Manager から同名 VM を起動することもできます。画面操作は Windows のブラウザで行います（ゲストはデスクトップなしの Linux です）。

「VMで動かす」の中立・空中歩行・停止は、VM内の `gar-servoctl` を実行します。空中歩行は中立確認用の出力後、振幅250・3周期で終了し、PWMをOFFにします。A＝中立、X＝空中歩行、B/Y＝停止。スティックは方向によらず空中歩行を開始し、離すと停止します。連続移動・旋回は未実装です。

「ブラウザデモ」の個別スライダー・ウェーブは従来の画面内デモです。VMへの命令ではありません。VM操作は専用の拡張 `vm-panel.js` からのみ提供し、通常の静的パネル／GARライブの読み取り専用契約を維持します。

## 構成と再利用

- VM: CPU 1、RAM 2 GB、ディスク上限16 GB。仮想化インターフェイスはKVM、SATAは2ポート。
- VMファイル・SSH鍵: 製品の親フォルダー `.gar-servopet-vm`。Gitに登録しません。
- NAT: Windows の `127.0.0.1:2226` → SSH、`127.0.0.1:8767` → Web 8080。
- 既存の `pg-queue-poc` VMとは独立しています。
- Ubuntu公式 cloud image (noble amd64 VMDK) の SHA256 を確認して導入しました。
- 依存: build-essential、libfuse3-dev、python3-aiohttp、CUSE対応Linuxカーネル。
- このPCでは2 CPU構成でLinux起動が止まる症状があったため、1 CPUにしています。Windows側のHyper-V設定は変更していません。
- `install.sh` は専用VirtualBoxゲストで実行します。2つのsystemdサービスを登録します。
- `server.py` は `/dev/i2c-1` がCUSE仮想デバイスであることを確認します。任意のコマンドやI2Cパスをブラウザから指定することはできません。
- キャリブレーションは製品の `hardware/servo-calibration.csv`、I2C設定だけ `simulation/hardware/i2c.csv` に分離しています。
- GarServoPet / Lyra / IMX91S で同じ構成を使えます。各製品から `deploy` すると、その製品のソースで同じVMを更新します。同時に3製品を実行する構成ではありません。

他の製品への再利用では、CUSEとWeb bridgeは共通部品、`server.py`の許可コマンド・校正設定・画面の割当ては製品固有です。

これは Linux アプリケーションと I2C/PWM のシミュレーションです。Lyra/RK3506 や i.MX91 の ARM CPU、ブート、実機の電流・トルク・重力・接地・転倒を再現しません。画面角度はPWMからの推定です。実機の試験を完了したことにはなりません。

実機と同じ`hardware/i2c.csv`を変更せず読みます。起動前にデバイスがLinux CUSE由来であることを確認し、物理I2C controllerでは動作を拒否します。

# host-inspector MCPコマンド実行仕様

## 実現機能

- MCPサーバ名: `host-diagnostics`
- MCPツール名: `run_command`
- 通信方式: Streamable HTTP
- MCPエンドポイント: `http://127.0.0.1:8765/mcp`

## 要求形式

`run_command` に次の形式でパラメータを渡す。

```json
{
  "command": "free",
  "args": ["-h"],
  "timeout_seconds": 30
}
```

- `command`: 許可コマンド名を1つ指定する。実行ファイルのパスは指定しない。
- `args`: 引数を分割した文字列配列。引数がない場合は `[]`と記載する。
- `timeout_seconds`: 1〜60の整数を指定する。デフォルト値は30。

## 許可コマンド

実行が許可されているコマンドは次の表のとおり。この一覧にないコマンドは実行できない。

| コマンド | 実行ファイル | 確認対象 |
|---|---|---|
| `rpm` | `/usr/bin/rpm` | インストール済みパッケージ |
| `ps` | `/usr/bin/ps` | プロセス |
| `df` | `/usr/bin/df` | ファイルシステム容量 |
| `free` | `/usr/bin/free` | メモリ |
| `uptime` | `/usr/bin/uptime` | 稼働時間、負荷平均 |
| `uname` | `/usr/bin/uname` | カーネル、OS識別情報 |
| `systemctl` | `/usr/bin/systemctl` | サービス、ユニット |
| `journalctl` | `/usr/bin/journalctl` | systemdジャーナル |
| `ss` | `/usr/sbin/ss` | ソケット、接続 |
| `lsof` | `/usr/sbin/lsof` | ファイル利用状況 |
| `vmstat` | `/usr/bin/vmstat` | CPU、メモリ、入出力統計 |
| `iostat` | `/usr/bin/iostat` | CPU、デバイス入出力統計 |
| `dmesg` | `/usr/bin/dmesg` | カーネルメッセージ |

## 制約事項

- 引数は最大64個、各引数の最大文字数は4096文字とする。
- `rpm` の引数は次の3要素に完全一致させる。それ以外の要求は拒否される。
  `["-qa", "--qf", "%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n"]`
- `systemctl` の第1引数は `status`、`show`、`is-active`、`is-failed`、`list-units`、`list-unit-files`、`list-dependencies` のいずれかとする。
- `journalctl` では `--vacuum-` で始まる引数、`--rotate`、`--flush`、`--sync`、`--setup-keys` を指定しない。
- `dmesg` では `-c`、`-C`、`--clear`、`--read-clear` を指定しない。
- `ss` では `--kill` または `K` を含む短縮オプションを指定しない。

## 実行例

各コマンドの実行例を記載する。あくまでも例であり、記載のコマンドを全て実行す指示ではない。対象ユニット、PID、期間は調査目的、調査対象に応じて置き換える。

```json
{"command":"uptime","args":[],"timeout_seconds":30}
{"command":"free","args":["-h"],"timeout_seconds":30}
{"command":"df","args":["-hT"],"timeout_seconds":30}
{"command":"ps","args":["-eo","pid,ppid,stat,%cpu,%mem,etime,cmd","--sort=-%cpu"],"timeout_seconds":30}
{"command":"systemctl","args":["status","対象ユニット","--no-pager"],"timeout_seconds":30}
{"command":"journalctl","args":["-u","対象ユニット","--since","2026-12-11 00:00:00","--no-pager","-o","short-iso"],"timeout_seconds":30}
{"command":"ss","args":["-lntup"],"timeout_seconds":30}
{"command":"vmstat","args":["1","5"],"timeout_seconds":30}
{"command":"iostat","args":["-xz","1","3"],"timeout_seconds":30}
{"command":"dmesg","args":["--level=err,warn"],"timeout_seconds":30}
{"command":"rpm","args":["-qa","--qf","%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n"],"timeout_seconds":30}
```

## 応答形式

コマンド実行が成功した時の戻り値は次のテキスト形式となる。

```text
Exit Code: <終了コード>
STDOUT:
<標準出力>
STDERR:
<標準エラー>
```

- 終了コードが0以外の場合も標準エラー出力を確認することができます。
- 引数チェックNG、タイムアウト、コマンド実行エラーは `ERROR: ...` 形式で返却される。
- 応答上限は20,000文字であり、超過時は末尾が切り詰められ、`[OUTPUT TRUNCATED]` が出力される。切り詰められた場合は対象や期間を絞って再取得する。

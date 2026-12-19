---
name: host-diagnostics
description: MCPサーバ host-diagnostics を経由してホストOSに対して許可されたコマンドを実行し、診断情報を取得するSkill
---

# host-diagnostics

## 目的と基本ルール

MCPサーバ `host-diagnostics` の `run_command` ツールを使用して、ホストOSに対するコマンド実行結果を取得する。

- ホストOSのコマンド実行は必ずMCPサーバ `host-diagnostics`経由で行い、許可コマンドと引数制約を厳守する。
- ホストOSの設定変更、サービスの起動・停止、ファイル変更など、状態を変更する操作は禁止する。
- 取得できない情報は推測せず、取得不可またはエラーとして報告する。

## MCP接続情報

| 項目 | 値 |
|---|---|
| MCPサーバ名 | `host-diagnostics` |
| MCPツール名 | `run_command` |
| 通信方式 | Streamable HTTP |
| エンドポイント | `http://127.0.0.1:8765/mcp` |

`host-diagnostics` サーバが提供する `run_command` を使用する。実際のツール一覧で利用可能なツール名を確認し、そのツール名を呼び出す。ツールが一覧に存在しない場合は、接続または登録の問題として報告し、別のコマンドで代替しない。

## リクエスト形式

`run_command` に次の形式でパラメータを渡す。

```json
{
  "command": "free",
  "args": ["-h"],
  "timeout_seconds": 30
}
```

- `command`: 許可コマンド名を1つ指定する。実行ファイルのパスは指定しない。
- `args`: 引数を分割した文字列配列。引数がない場合は `[]`。
- `timeout_seconds`: 1〜60の整数。通常は30秒を使用する。
- 引数は最大64個、各引数は最大4096文字。
- `args` はシェル文字列ではなく、引数ごとの配列にする。パイプやリダイレクトなどのシェル構文は指定しない。

## 許可コマンド

次のコマンドのみを実行可能とする。一覧にないコマンドは実行しない。

| コマンド | ホスト上の実行ファイル | 確認対象 |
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

## コマンド固有の制約

### rpm

引数は次の3要素に完全一致させる。それ以外の要求は拒否される。

```json
[
  "-qa",
  "--qf",
  "%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n"
]
```

RPMパッケージ一覧の取得要求：

```json
{
  "command": "rpm",
  "args": [
    "-qa",
    "--qf",
    "%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n"
  ],
  "timeout_seconds": 30
}
```

特定のパッケージ名の存在有無を調べる場合も、RPMに検索条件を追加しない。この形式で一覧を取得し、返却結果から該当パッケージを抽出する。

### systemctl

第1引数は次のいずれかに限定する。

- `status`
- `show`
- `is-active`
- `is-failed`
- `list-units`
- `list-unit-files`
- `list-dependencies`

例：

```json
{"command":"systemctl","args":["status","対象ユニット","--no-pager"],"timeout_seconds":30}
```

サービスの起動・停止・再起動、ユニット設定の変更は禁止する。

### journalctl

次の引数は禁止する。

- `--vacuum-` で始まる引数
- `--rotate`
- `--flush`
- `--sync`
- `--setup-keys`

例：

```json
{"command":"journalctl","args":["-u","対象ユニット","--since","2026-12-11 00:00:00","--no-pager","-o","short-iso"],"timeout_seconds":30}
```

対象ユニットや期間は調査指示に合わせて置き換える。

### dmesg

次の引数は禁止する。

- `-c`
- `-C`
- `--clear`
- `--read-clear`

例：

```json
{"command":"dmesg","args":["--level=err,warn"],"timeout_seconds":30}
```

### ss

`--kill`、または `K` を含む短縮オプションは禁止とし、参照目的のオプションだけを使用する。

例：

```json
{"command":"ss","args":["-lntup"],"timeout_seconds":30}
```

## 実行例

以下はリクエスト形式の例である。実行例であるため、実際には調査目的に必要なコマンドを選択する。対象ユニット、PID、期間などは調査対象に応じて置き換える。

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

## レスポンス形式とエラー処理

成功時の戻り値：

```text
Exit Code: <終了コード>
STDOUT:
<標準出力>
STDERR:
<標準エラー>
```

- 終了コードが0以外の場合も、標準出力と標準エラーを確認する。
- 引数チェックNG、タイムアウト、コマンド実行エラーは `ERROR: ...` 形式で返却される。エラーは成功として扱わず、実行結果を正確に記録する。
- レスポンス上限は20,000文字。超過時は末尾が切り詰められ、`[OUTPUT TRUNCATED]` が出力される。その場合は対象や期間を限定してコマンドを再実行する。

## 実行手順と報告

1. 調査指示から必要な情報を決定する。
2. `host-diagnostics` Skillの許可コマンドと引数制約を確認する。
3. `run_command` を使い、調査に必要なコマンドを実行し、結果を取得する。
4. 終了コード、標準出力、標準エラー、エラー表示などの実行結果を確認する。
5. 呼び出し元エージェントに実行コマンド、実行結果を報告する。

MCPツールが利用できない、Skillの内容を確認できない、または許可されたリクエストを実行できない場合は調査を中止して呼び出し元エージェントに報告する。

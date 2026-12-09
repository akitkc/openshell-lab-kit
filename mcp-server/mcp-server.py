import subprocess
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

# MCP Server
mcp = MCPServer("host-diagnostics")

# 実行を許可するコマンド
ALLOWED_COMMANDS = {
    "rpm": "/usr/bin/rpm",
    "ps": "/usr/bin/ps",
    "df": "/usr/bin/df",
    "free": "/usr/bin/free",
    "uptime": "/usr/bin/uptime",
    "uname": "/usr/bin/uname",
    "systemctl": "/usr/bin/systemctl",
    "journalctl": "/usr/bin/journalctl",
    "ss": "/usr/sbin/ss",
    "lsof": "/usr/sbin/lsof",
    "vmstat": "/usr/bin/vmstat",
    "iostat": "/usr/bin/iostat",
    "dmesg": "/usr/bin/dmesg",
}

# systemctlで許可する操作
SYSTEMCTL_ALLOWED_ACTIONS = {
    "status",
    "show",
    "is-active",
    "is-failed",
    "list-units",
    "list-unit-files",
    "list-dependencies",
}

MAX_OUTPUT_LENGTH = 20000

@mcp.tool()
def run_command(
    command: str,
    args: list[str] | None = None,
    timeout_seconds: int = 30,
) -> str:
    """
    Linuxの診断コマンドを実行する。

    command: 実行するコマンド名
    args: コマンドに渡す引数
    timeout_seconds: タイムアウト秒数（1～60）
    """

    # コマンドの許可チェック
    if command not in ALLOWED_COMMANDS:
        return f"ERROR: Command not allowed: {command}"

    args = args or []

    # 引数の検証
    if len(args) > 64:
        return "ERROR: Too many arguments"

    if any(
        not isinstance(arg, str)
        or "\x00" in arg
        or len(arg) > 4096
        for arg in args
    ):
        return "ERROR: Invalid arguments"

    # タイムアウトの検証
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or not 1 <= timeout_seconds <= 60
    ):
        return "ERROR: timeout_seconds must be between 1 and 60"

    # rpmの操作制限
    if command == "rpm":
        if args != [
            "-qa",
            "--qf",
            "%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n",
        ]:
            return "ERROR: rpm arguments not allowed"

    # systemctlの操作制限
    if command == "systemctl":
        if not args or args[0] not in SYSTEMCTL_ALLOWED_ACTIONS:
            return "ERROR: systemctl action not allowed"

    # journalctlの変更系オプションを禁止
    if command == "journalctl":
        forbidden = (
            "--vacuum-",
            "--rotate",
            "--flush",
            "--sync",
            "--setup-keys",
        )

        if any(arg.startswith(forbidden) for arg in args):
            return "ERROR: journalctl option not allowed"

    # dmesgのログ消去操作を禁止
    if command == "dmesg":
        if any(arg in ("-c", "-C", "--clear", "--read-clear") for arg in args):
            return "ERROR: dmesg option not allowed"

    # ssの接続強制終了操作を禁止
    if command == "ss":
        if any(
            arg == "--kill"
            or (arg.startswith("-") and "K" in arg[1:])
            for arg in args
        ):
            return "ERROR: ss kill option not allowed"

    executable = ALLOWED_COMMANDS[command]

    # コマンド実行
    try:
        result = subprocess.run(
            [executable, *args],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_seconds,
            shell=False,
            cwd="/",
            env={
                "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
                "LANG": "C",
                "SYSTEMD_PAGER": "cat",
                "SYSTEMD_COLORS": "0",
            },
        )

        output = (
            f"Exit Code: {result.returncode}\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )

        if len(output) > MAX_OUTPUT_LENGTH:
            output = output[:MAX_OUTPUT_LENGTH] + "\n[OUTPUT TRUNCATED]"

        return output

    except subprocess.TimeoutExpired:
        return f"ERROR: Command timed out ({timeout_seconds}s)"

    except OSError as e:
        return f"ERROR: {type(e).__name__}: {e}"

    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"

# MCP Server起動
if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8765,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[
                "host.openshell.internal:8765",
                "127.0.0.1:8765",
            ],
        ),
    )

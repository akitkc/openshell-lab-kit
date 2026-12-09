import anyio
from mcp import Client

MCP_SERVER_URL = "http://127.0.0.1:8765/mcp"

# テストケース
TEST_CASES = [
    {
        "name": "CPU・稼働状況",
        "command": "uptime",
        "args": [],
    },
    {
        "name": "プロセス一覧",
        "command": "ps",
        "args": ["-ef"],
    },
    {
        "name": "メモリ使用量",
        "command": "free",
        "args": ["-m"],
    },
    {
        "name": "ディスク使用量",
        "command": "df",
        "args": ["-h"],
    },
    {
        "name": "OS情報",
        "command": "uname",
        "args": ["-a"],
    },
    {
        "name": "インストール済みRPMパッケージ一覧",
        "command": "rpm",
        "args": [
            "-qa",
            "--qf",
            "%{NAME}\t%{VERSION}\t%{RELEASE}\t%{ARCH}\n",
        ],
    },
    {
        "name": "SSHサービス状態",
        "command": "systemctl",
        "args": ["is-active", "sshd"],
    },
    {
        "name": "TCP接続状態",
        "command": "ss",
        "args": ["-ant"],
    },
    {
        "name": "許可されていないコマンド",
        "command": "bash",
        "args": ["-c", "id"],
    },
]

async def main():
    async with Client(MCP_SERVER_URL) as client:

        # MCP接続情報
        print("=== MCP Connection ===")
        print(f"Protocol Version: {client.protocol_version}")
        print(f"Server Info: {client.server_info}")

        # ツール一覧
        tools = await client.list_tools()

        print("\n=== Available Tools ===")

        for tool in tools.tools:
            print(f"- {tool.name}: {tool.description}")

        # run_commandの存在確認
        tool_names = [tool.name for tool in tools.tools]

        if "run_command" not in tool_names:
            print("\nERROR: run_command tool not found")
            return

        # コマンド実行テスト
        for test in TEST_CASES:

            print("\n" + "=" * 60)
            print(f"TEST: {test['name']}")
            print(f"COMMAND: {test['command']}")
            print(f"ARGS: {test['args']}")
            print("=" * 60)

            try:
                result = await client.call_tool(
                    "run_command",
                    {
                        "command": test["command"],
                        "args": test["args"],
                        "timeout_seconds": 30,
                    },
                )

                if result.is_error:
                    print("MCP ERROR")
                else:
                    print("MCP SUCCESS")

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)
                    else:
                        print(content)

            except Exception as e:
                print(f"EXCEPTION: {type(e).__name__}: {e}")

if __name__ == "__main__":
    anyio.run(main)

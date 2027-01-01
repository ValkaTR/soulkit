# McpLink, ready to use

The character reaches Resonite through [McpLink](https://github.com/Maurdekye/mcplink), a mod by Maurdekye (MIT, [LICENSE](LICENSE)). `McpLink.dll` here is built from it with our changes, for Resonite 2026.12.24.1224. You need not compile anything:

`./setup.sh` does the first two of these steps for you.

1. Install [ResoniteModLoader](https://github.com/resonite-modding-group/ResoniteModLoader#installation).
2. Close Resonite and run `python3 tools/install_mcplink.py` in the project folder. It checks the file, finds Resonite and keeps an older McpLink. By hand: copy `McpLink.dll` into `rml_mods/` in the Resonite folder.
3. In Steam, the launch options need `-LoadAssembly Libraries/ResoniteModLoader.dll`. If Resonite is up, `curl -s localhost:7357/mcp` gets an answer.

Do not replace it with the original one: the program needs the tools below, and the original answers any web page.

## What we changed

`soulkit.patch` adds:

- a voice recorder for one named person, started by a button and 60 seconds long at most, and a "virtual ear" for the sounds of the world, without people
- tools for the Contacts tab, and one that closes a world the character has left
- a user picked up by a laser stays upright in the hand
- **requests from web pages are refused.** Without this, any page open in your browser could call the tools of the mod
- built for .NET 11, and without hot reload

## Building it yourself

If you would rather not trust a ready-made file, or an update of Resonite has broken it, build it with the .NET 11 SDK:

    git clone https://github.com/Maurdekye/mcplink
    cd mcplink
    git checkout b92fcf48f0f029d374c8fa96f1bf2cce92628d7d
    git apply /path/to/soulkitx/mcplink/soulkit.patch
    dotnet build McpLink.csproj -c Release -p:ResonitePath=/path/to/Resonite

The result is `bin/Release/McpLink.dll`.

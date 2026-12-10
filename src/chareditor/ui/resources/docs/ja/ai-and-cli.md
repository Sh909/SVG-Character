# AI とコマンドライン

## AI から使う

`chareditor-mcp` は MCP サーバーで、Claude などのクライアントが描画の作成、スケルトンの設定、アニメーション、プレビューの確認、エクスポートを行えます。Claude Code に追加するには:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

既定ではサーバーにウィンドウはなく、メモリ上の 1 つのプロジェクトで作業します。AI が保存またはエクスポートするまで何も書き込まれません。保存された `.chrproj` をアプリで開くと作業を確認できます。

## AI の作業を見る

アプリで **編集 ▸ AI 接続を許可** をオンにし (オンにするまではオフです)、AI に接続を頼みます。すると開いているドキュメントを編集します。変更はキャンバスに表示され、`Ctrl+Z` で元に戻せ、履歴は共有されます。接続中:

- AI はプロジェクトを開くときや開始するときに未保存の変更を破棄できませんが、プロジェクトを保存でき、AI の元に戻すがあなたの最後の編集を取り消すことがあります。
- ドラッグ中やダイアログ表示中は AI の呼び出しは待機し、30 秒後に再試行するよう伝えられます。
- 接続できるのは自分のユーザーアカウントで動くプログラムのみで、接続を受け付けられるのは一度に 1 つのウィンドウです。

## コマンドライン

`chareditor-cli` はビルドパイプライン用にプロジェクトを読み取ります。編集はしません。

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

`export` の形式は `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot`, `unity` です。すべてのオプションは `chareditor-cli <command> --help` で確認できます。

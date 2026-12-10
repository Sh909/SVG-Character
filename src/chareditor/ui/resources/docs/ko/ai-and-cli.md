# AI 및 명령줄

## AI에서 사용

`chareditor-mcp`는 MCP 서버로, Claude 같은 클라이언트가 그림을 만들고, 스켈레톤을 넣고, 움직이고, 미리 보기를 확인하고, 내보낼 수 있게 합니다. Claude Code에 추가하려면:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

기본적으로 서버에는 창이 없고 메모리의 프로젝트 하나로 작업합니다. AI가 저장하거나 내보내기 전에는 아무것도 기록되지 않습니다. 저장된 `.chrproj`를 앱에서 열면 작업을 볼 수 있습니다.

## AI 작업 지켜보기

앱에서 **편집 ▸ AI 연결 허용**을 켜고 (직접 켜기 전까지 꺼져 있습니다) AI에게 연결을 요청합니다. 그러면 열린 문서를 편집합니다. 변경은 캔버스에 나타나고 `Ctrl+Z`로 취소하며, 기록은 공유됩니다. 연결된 동안:

- AI는 프로젝트를 열거나 시작할 때 저장하지 않은 변경을 버릴 수 없지만 프로젝트를 저장할 수 있고, AI의 실행 취소가 사용자의 마지막 편집을 취소할 수 있습니다.
- 드래그 중이거나 대화 상자가 열려 있으면 AI의 호출은 기다리며, 30초 후 다시 시도하라는 안내를 받습니다.
- 자신의 사용자 계정으로 실행되는 프로그램만 연결할 수 있고, 한 번에 창 하나만 연결을 받을 수 있습니다.

## 명령줄

`chareditor-cli`는 빌드 파이프라인을 위해 프로젝트를 읽습니다. 편집하지는 않습니다.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

`export` 형식은 `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot`, `unity`입니다. 모든 옵션은 `chareditor-cli <command> --help`로 확인합니다.

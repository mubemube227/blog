# 发布前的人工判断（机械步骤用 scripts/ci）

给专门负责发布文章的会话。建 workspace、同步 bundle、BGM 复制、构建校验都已经在 `scripts/ci/` 里；这份文档只保留脚本不能替你决定的事。

## 两个词

- **workspace**：`D:\MDzz\AI\boke\articles\<中文名>\`。一篇文章的唯一编辑处，在 git 仓库外；目录名用中文。
- **bundle**：`content/posts/<slug>/`。只放发布副本 `index.md` + `images/*.webp`，由 `prepare_bundle.py` 从 workspace 生成；不直接编辑。`<slug>` 用英文/罗马音。

## 接素材

需要：标题、作品名、版式（A/B/C）、正文、作品数据（原名、社团/工作室、发售日、总分、雷达、标签）、BGM（mp3 + 曲名/作者；默认每篇一首，豁免除外）。

分工：会话查原名/社团/发售日；用户给评分、雷达、标签。slug 与用户确认。

完成：这些信息明确；BGM 曲名/作者已确认（mp3 可稍后，发布前补齐）或已获明确豁免。

## 创建与同步

```bash
python scripts/ci/new_post.py --slug <slug> --name "<中文名>"
# 编辑 workspace/index.md 和 配图/ 后：
python scripts/ci/prepare_bundle.py --workspace "<workspace>" --slug <slug>
python scripts/ci/build_check.py --drafts
```

`prepare_bundle.py` 会改写图片路径和 C 版式标记、清理模板说明、复制唯一 mp3，并校验 bundle。版式与字段类型见 `schemas/post.schema.json` 和 `archetypes/posts/index.md`。

## BGM

- 默认每篇文章发布前必须有且只有一首 BGM；workspace 根目录只放一个 mp3（建议 `bgm.mp3`）；用户明确豁免的除外。
- `bgm.title`、`bgm.artist` 必须填；`bgm.src` 只作记录，模板按 slug 读取 `static/audio/<slug>/bgm.mp3`。
- `draft: false` 前必须补齐；不要用 `bgm.wav` 占位。豁免文章在 `候选/selected.md` 记录用户豁免。

## 预览与人工验收

- 预览读的是 bundle，不是 workspace；改了 workspace 必须重跑 `prepare_bundle.py`。
- 启动 `hugo-reimu-1314`（端口 1314；以 `.claude/launch.json` 为准），打开 `http://localhost:1314/posts/<slug>/`，截四张到 `workspace/预览/`：1280 亮、1280 暗、1024、390。
- 检查：A/B/C 卡片布局、A/C 封面填满、字段/标签对齐、图片加载、雷达数值、C 锚点、手机无横向滚动、暗色可读、日期/字数在底部右侧、卡片上方无可见分割线、文章头图高度、BGM 唱片显示且可播放（曲名/作者正确；豁免文章无唱片）。
- 外观改动先按 `docs/DESIGN.md` 的前端验收流程走；未 PASS 不说「完成」。

## 发布

只有用户明确说「发布 / 上线 / 推」才执行：

1. workspace/index.md：`draft: false`，`date` = 发布日（默认今天，不写未来）。
2. 重跑 `prepare_bundle.py`；再跑 `build_check.py`（不带 `--drafts`）。
3. `git add content/posts/<slug> static/audio/<slug> [本次相关模板/CSS/规范]`；`git commit -m "新文章：<标题>"`；`git push origin main`。不要 `git add .`。
4. 上线后打开 `https://revue-starlight.cv/posts/<slug>/` 复查文章、图片、卡片、手机端和 BGM；备用地址 `https://blog-7as.pages.dev` 保留。

## 不能做的事

- 不直接改 `themes/reimu/`；不改 `hugo.toml` 的 `baseURL`。
- 不启用 Google Fonts、境外 CDN、烟花 / Live2D / 自动播放媒体。
- 不替用户开关代理、不改系统代理设置。
- 不把凭据、内网地址、未公开素材发给第三方服务。
- 不擅自发布、推送、上传；没有用户明确说「发布 / 上线 / 推」，不 commit、不 push。
- 默认不发布缺少 BGM 的文章；用户明确豁免的除外。
- 不删除 workspace 里的原始图、候选图或 2x PNG；只清理由 workspace 复制的 bundle。

## 给新会话的开场提示

> 你负责「瓜圣帝君的博客」的文章发布。先读 `CLAUDE.md`、`docs/PUBLISHING-NOTES.md`、`docs/IMAGE-SOURCING.md`，再等素材。每篇文章一个 workspace：`D:\MDzz\AI\boke\articles\<中文名>\`；用 `scripts/ci/prepare_bundle.py` 生成 bundle 并把唯一 mp3 复制为 `static/audio/<slug>/bgm.mp3`。默认每篇必须有且只有一首 BGM（豁免除外）。先确认版式（A/B/C）和 slug；预览截 1280 亮/暗、1024、390 四张给我确认；没有我的明确同意，不要 commit、不要 push。
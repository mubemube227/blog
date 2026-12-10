# 项目说明

Hugo 博客。构建/检查（本机 `python` 可能是应用商店占位；失败时用 `python3` 或 `C:/Users/shiki/miniconda3/python.exe`）：

- `python scripts/ci/check.py` — front matter 类型、bundle、配置、主题锁、单测
- `python scripts/ci/build_check.py --drafts` — 构建（自动加 Dart Sass）
- 发布文章：workspace 在仓库外 `D:\MDzz\AI\boke\articles\<中文名>\`；用 `python scripts/ci/prepare_bundle.py --workspace <ws> --slug <slug>` 生成 bundle；字段见 `schemas/post.schema.json` 与 `archetypes/posts/index.md`。

硬规则（自动检查覆盖不了的）：

- 不改 `themes/reimu/`；不改 `hugo.toml` 的 `baseURL`；没有用户明确说「发布 / 上线 / 推」，不 commit、不 push。
- 大陆读者：不用 Google Fonts/境外 CDN；不新增自动播放媒体；平板 761–1199px（验收宽度 1024）冻结。
- 外观改动、找图/超分、部署/评论接线分别读 `docs/DESIGN.md`、`docs/IMAGE-SOURCING.md`、`docs/DEPLOY.md`。发布前的人工验收与 BGM 豁免见 `docs/PUBLISHING-NOTES.md`。
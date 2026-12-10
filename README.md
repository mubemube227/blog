# 瓜圣帝君的博客 —— 源码仓库

Hugo 静态博客，主题 **Reimu**，托管在 Cloudflare Pages，评论用 Twikoo（当前未启用后端）。
首页是「标题画面 + 景深转场 + 玻璃存档栏」；文章页是场景头图。设计基调与硬规则见 `CLAUDE.md`。

## 常用命令

```bash
# 全量检查（类型、bundle、配置、主题锁、单测）
python scripts/ci/check.py

# 本地构建（自动加 Dart Sass；草稿加 --drafts）
python scripts/ci/build_check.py

# 新建文章 workspace（仓库外 articles/<中文名>/）
python scripts/ci/new_post.py --slug <slug> --name "<中文名>"

# 把 workspace 同步成发布 bundle，并校验
python scripts/ci/prepare_bundle.py --workspace "<workspace>" --slug <slug>
```

本机 `python` 可能是应用商店占位；失败时用 `python3` 或 `C:/Users/shiki/miniconda3/python.exe`。

发布前的人工判断、BGM 豁免与验收见 `docs/PUBLISHING-NOTES.md`；设计约束见 `docs/DESIGN.md`；找图/超分见 `docs/IMAGE-SOURCING.md`；部署账号步骤见 `docs/DEPLOY.md`。

## 目录

| 路径 | 作用 |
| --- | --- |
| `hugo.toml` | 站点级配置（地址、语言、输出、Markdown） |
| `config/_default/params.yml` | Reimu 参数（菜单、侧栏、配色、评论、特效） |
| `content/posts/` | 文章；新文章是 `<slug>/index.md` + `<slug>/images/`，旧文章是 `<slug>.md` |
| `archetypes/posts/` | 新文章模板；字段类型见 `schemas/post.schema.json` |
| `layouts/` | 主题模板覆盖（header、文章、作品卡、搜索、404 等） |
| `static/css/` | `custom.css`、首页 V6/V7 `gs-v6.css` / `gs-v7.css` |
| `static/js/`、`assets/js/` | 主题切换、BGM、搜索 |
| `data/` | 随机封面、友链 |
| `scripts/ci/` | 发布/校验脚本（check、prepare_bundle、build_check、validate_content） |
| `docs/` | 设计、发布判断、找图、部署的按需参考 |
| `themes/reimu/` | 主题本体，不要直接改 |

顶部导航只有首页、搜索、关于；`/archives/`、`/tags/` 已关闭，分类页保留。

## 评论

Reimu 内置 Twikoo，前端 2.0.17 已在本地 `static/resources/twikoo@2.0.17/`。`params.yml` 的 `twikoo.envId` 留空时文章页不加载评论脚本、不显示评论区。既定后端是 **Netlify + MongoDB Atlas**（不要走 Cloudflare Workers：workers.dev 在大陆 DNS 污染不可达，且不支持 SMTP 邮件通知）。接线步骤见 `docs/DEPLOY.md`。

## 上线

见 `docs/DEPLOY.md`（GitHub + Cloudflare Pages + Twikoo，需要用户自己的账号）。
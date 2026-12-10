# 设计约束与验收（外观改动前读）

## 基调

紫蓝色二次元但克制。首页是整屏标题画面（竖排站名 + 右下菜单），点「开始阅读」推近失焦进入半透明玻璃「存档栏」；文章页是场景头图，标题压在底部。特效只保留暗色模式、加载动画、卡片悬浮、目录、首页两拍转场。**不要**开启烟花、灵梦鼠标指针、Live2D、音乐播放器，也不要新增自动播放的媒体。

## 平板冻结

761–1199px（验收宽度 1024）的布局、字号、间距、卡片和页面样式已冻结。除用户明确要求，不改该宽度档；桌面 1280、手机 390 照常。桌面/手机改动波及 1024 时，必须让 1024 保持不变；1024 只作回归检查，不提平板改版。

## 前端设计与验收（外观改动必走）

1. 动手前用 Skill 调用 `anthropic-skills:frontend-design`，先写简短方案（结构、字阶、间距、颜色、对齐）。每个新的外观请求都重新调用。
2. 改完启动预览，截四张到 `scripts-tmp/acceptance/`：1280 亮、1280 暗、1024、390。
3. 创建一个只读命名子 agent `design-reviewer`，把「用户原始要求 + 截图路径 + 改了什么」发给它，用视觉能力判 PASS / FAIL。评审至少覆盖：需求逐条满足、视觉层级、对齐与间距、字号/行高、亮暗对比、三档宽度、是否像模板化默认样式。
4. FAIL 按清单改完重截再审，直到 PASS；有分歧向用户说明。未 PASS 不说「完成」。
5. 1024 只核对是否保持不变；因桌面/手机改动导致 1024 回归时，优先撤销波及改动，不重设计平板。

## 代码契约

- 首页 V6/V7 样式必须以 `body:has(#header .ts-menu)` 限定首页，避免波及文章页/分类页/搜索页。卡片模板 `layouts/partials/post.html` 必须保留 `post-wrapper` / `post-wrap` / `post-info` 类；`scripts/ci/check_repo.py` 会检查。
- V5/V6/V7 在同一次提交里，`git revert` 该提交即可回滚；删除 `layouts/partials/header.html` 覆盖文件可恢复主题原 header。
- Galgame 字段契约以 `schemas/post.schema.json` 和 `archetypes/posts/index.md` 为准。A/B/C = `review_layout: top`（一项/多项）或 `sections`（正文 `{{< game id="..." >}}`）；`score` 和 `radar` 四项必须是 0–10 数字；C 的 shortcode id 必须与 `games[].id` 对应。作品卡/雷达/正文图的实现见 `layouts/partials/post/game-*.html`、`layouts/shortcodes/game*.html`、`static/css/custom.css`。
- BGM 行为见 `layouts/partials/post/bgm.html` + `static/js/bgm-player.js`；不自动播放，滚出视口停靠。

## 已定决策

- 顶部导航只有首页/搜索/关于；`/archives/`、`/tags/` 已关闭，分类页保留。
- 搜索用本地 Fuse.js，不要切 Algolia。
- Twikoo 评论：`params.yml` 的 `twikoo.envId` 留空时不加载评论；既定后端是 Netlify + MongoDB Atlas，不走 Cloudflare Workers（workers.dev 在大陆不可达且无 SMTP 通知）。
- 可选优化方向（横幅/头像/封面替换、作品卡增强、资源裁剪、OG 图等）是 backlog，等用户挑，不要一次全做。
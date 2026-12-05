# 瓜圣帝君的博客 —— 源码仓库

Hugo 静态博客，主题 **Reimu**，托管在 Cloudflare Pages，评论用 Twikoo。

首页是「标题画面」：整屏插画 + 竖排站名，点「开始阅读」经景深转场进入半透明玻璃的「存档栏」文章列表；文章页是场景头图（桌面 440px / 手机 400px；平板 1024 冻结），标题压在图的底部。细节见 `CLAUDE.md` 的「首页标题画面与转场」。

## 日常写作与发布（最常用）

1. 新建文章：用 `hugo new content posts/<slug>` 生成模板（只给目录名，不要加
   `/index.md`），然后把整个目录移到仓库外的 workspace
   `D:\MDzz\AI\boke\articles\<中文名>\`。workspace 是唯一编辑处；目录名用中文（作品名或文章标题），URL 的 `<slug>` 仍用英文/罗马音。
2. 写文章：编辑 workspace 的 `index.md`，照模板填标题、正文、版式、作品数据；
   `draft: true` 是草稿，写完改成 `false` 才会发布
   - `cover`：页面头图/列表封面；先写文件名（如 `cover.webp`），发布前由发布会话
     改成 `/posts/<slug>/images/cover.webp`；不填会从 `data/covers.yml` 的占位图里随机取
   - 可选 `banner`：文章页顶部大图；不填则使用 `cover` 或全局横幅
3. 配图：最终 WebP 放 workspace 的 `配图/`，正文用 `game-gallery` 引入
   （见下面「Galgame 评测组件」）；候选图、2x、原图、截图分别在 workspace 的
   `候选/`、`超分/`、`原图/`、`预览/`。发布前只把 `index.md` +
   `配图/*.webp` 复制到 `content/posts/<slug>/`。
4. 发布：确认内容和版式后才提交；只提交本次改动：文章 bundle、相关模板/CSS/规范文件；有 BGM 再提交 `static/audio/<slug>`；不要 `git add .`。
   ```
   git add content/posts/<slug> ...
   git commit -m "新文章：标题"
   git push
   ```
   Cloudflare Pages 会自动构建，2~3 分钟后上线。workspace、候选图、2x、原图、截图都不提交。

## Galgame 评测组件

三种版式统一叫 **A / B / C**：

- **A 版式**：单作品，`review_layout: top` + 一个 `games` 条目，整行四块卡 + 一篇完整正文。非 Galgame（如 007）也用 A 版式，省略 `radar` 即可，卡片自动不显示雷达/四维面板。
- **B 版式**：多作品，卡片置顶，`review_layout: top` + 多个 `games` 条目，正文整体写。
- **C 版式**：多作品，分段插卡，`review_layout: sections` + 正文 `{{< game id="..." >}}`。

A 和 B 共用 `top`，模板按 `games` 数量自动切换；单作品旧写法 `game:` 仍兼容。

```yaml
cover: /posts/<slug>/images/cover.webp
review_layout: top   # A/B 用 top（单作品一项 / 多作品多项）；C 用 sections
games:
  - id: game-id
    title: 游戏名
    original_title: ヨスガノソラ
    original_title_lang: ja   # 原名语言；英文用 en
    tags: [ADV, 乡村, 妹系]
    studio: 社团
    studio_label: 社团        # 可选；非社团写「工作室」等
    release: 2024-06-28
    score: 8.6
    cover: /posts/<slug>/images/cover-<id>.webp
    # radar 可选；非 Galgame 可整段删除，卡片不显示雷达/四维面板
    radar:
      story: 6
      character: 8
      music: 6
      art: 7
```

> 旧文章仍用 `/images/games/...`；新文章的图片在 workspace 的 `配图/`，发布副本在
> `content/posts/<slug>/images/`，由发布会话把文件名改成 `/posts/<slug>/images/...`。

- **A 版式**（`top` + 一项）：桌面（≥1200）封面固定 320px 宽、填满卡片高度（`object-fit: cover`，必要时裁切；卡片高度随文字区）；标题 26px；字段固定标签列（桌面 48px/10），值列和标签胶囊与标题/字段标签左缘对齐；最右是雷达与总分（无 `radar` 时收窄为 128px 总分栏）。≤1199 封面通高在左、右侧文字与雷达上下排列。手机端（≤760）A/B/C 统一为：封面自然比例不裁切、标题 24px 与评分同排、名称/社团/发行时间、标签、有雷达时显示四维面板，雷达隐藏。
- **B 版式**（`top` + 多项）：卡片在正文前双列并排（窄屏单列），标题横跨卡片、评分在右下，左列是封面+雷达，右侧依次是原名、社团、发售日、标签。不加标题、不关联正文，正文继续写整体评测；≤760 同样切到手机卡。
- **C 版式**（`sections`）：写作时在每段开头写 `<!-- game: 作品名 -->`，发布前由发布会话替换成 `{{< game id="game-id" >}}`；卡片标题即该段 h2 和锚点，首张卡前可写导语。C 卡直接复用 A 卡的 `game-review--feature` 布局（桌面封面 320px 宽、填满卡片高度，裁切；平板封面通高；≤760 与 A/B 共用手机卡），单作品一般不用。
- 每项使用自己的 `cover`；顶层 `cover` 只做文章头图；`id` 用于 C 版式插卡。
- `original_title`、`original_title_lang`、`studio_label`、`tags` 可选；`tags` 只展示，不会生成站点标签页。`radar` 可选，省略时卡片不显示雷达/四维面板。
- `original_title` 可写 YAML 多行（如正篇与 FD 各占一行，换行按行显示）；桌面多行时字号自动降为 12px，单行原名保持原样。
- 总分 10 分制；雷达图由 Hugo 内联 SVG 根据四项分数生成，以 4 分为起点（中心 = 4、外圈 = 10），不再使用图片。
- 顺序固定为剧情（上）、人设（右）、音乐（下）、美术（左），每项 0–10；分数直接标在四项标签后，不额外放刻度注记。
- 缺字段会显示“待补”并在构建日志警告，不阻塞预览；`radar` 整段省略属于非 Galgame 的合法写法，不按缺字段处理。
- C 版式建议设置 `toc: false`，模板不会自动生成作品目录。
- 正文视觉图用 `game-gallery`：

```go
{{< game-gallery >}}
![游戏截图 1](/posts/<slug>/images/01.webp)
![游戏截图 2](/posts/<slug>/images/02.webp)
{{< /game-gallery >}}
```

写作时只写文件名（如 `![游戏截图 1](01.webp)`），发布会话会改成站点绝对路径。

两张都是横图时并排，否则上下；点击用主题自带灯箱放大。

A 版式样本：`content/posts/galgame-demo.md`（单作品，`draft: true`）；B 版式样稿：`content/posts/yosuga-no-sora.md`（两卡）；C 版式演示：`content/posts/c-layout-demo.md`（`draft: true`）。这三个都是旧的扁平结构，仅作版式参考；新文章从 `archetypes/posts/` 的模板开始。旧 `game:` 写法仍兼容，但不再作为新文章示例。

新建文章用 `hugo new content posts/<slug>`（只给目录名），会套用 `archetypes/posts/` 的目录模板；生成后把整个目录移到 `D:\MDzz\AI\boke\articles\<中文名>\`。完整发布流程（workspace、找图、超分、预览、验收）见 [PUBLISHING.md](PUBLISHING.md)。

## 本地预览（可选）

Reimu 主题使用 SCSS。Hugo 0.170.1 自身不再内置 Sass 编译器，需要另外装 **Dart Sass**：

1. 安装 Hugo 0.170.1（或更高）和 Dart Sass
2. 确认命令行里能运行 `sass --version`
3. 在仓库根目录运行 `hugo server -D`，打开 http://localhost:1313

本地构建验证同样要能找到 `sass`：

```
hugo --gc --minify
```

如果报 `TOCSS-DART ... You need to install Dart Sass`，就是 Dart Sass 没装好或不在 PATH 里。

## 目录说明

| 路径 | 作用 |
| --- | --- |
| `hugo.toml` | 站点级配置：地址、语言、输出格式、Markdown |
| `config/_default/params.yml` | Reimu 主题参数：菜单、横幅、侧栏、配色、评论、特效 |
| `content/posts/` | 文章（首页展示；`/posts/` 列表页已关闭）。新文章只放发布副本 `<slug>/index.md` + `<slug>/images/`；旧文章仍是 `<slug>.md` |
| `D:\MDzz\AI\boke\articles\<中文名>\` | 新文章 workspace（仓库外，唯一编辑处）：`index.md`、`配图/`、`候选/`、`超分/`、`原图/`、`预览/` |
| `archetypes/posts/` | 新文章模板（`index.md` + `images/.gitkeep`）；`hugo new content posts/<slug>` 生成后移到 workspace |
| `PUBLISHING.md` | 发布主流程（workspace/bundle、找图、超分、预览、验收） |
| `content/about.md` | 关于页 |
| `content/search.md` | 搜索页 |
| `static/images/banner.svg` | 首页/文章页横幅（当前是占位图，可替换） |
| `content/posts/<slug>/images/` | 新文章的发布副本配图（WebP；真实源在 workspace 的 `配图/`，旧文章仍在 `static/images/games/<slug>/`） |
| `static/avatar/avatar.png` | 头像（透明线稿，512×512，细灰描边） |
| `static/favicon.ico` | 浏览器标签页图标（16–256 多尺寸，透明；16/32 带 1px 描边） |
| `data/covers.yml` | 文章卡片随机封面 |
| `static/css/custom.css` | 自定义样式：V5 设计令牌（`--gs-*`）、搜索页、手机端标题、深色强调色、主题切换短过渡 |
| `static/css/gs-v6.css`、`static/css/gs-v7.css` | 首页标题画面（V6）与景深转场 / 玻璃存档栏（V7）；必须在 custom.css 之后加载 |
| `layouts/partials/header.html` | 覆盖主题 header：首页标题画面结构 + 转场脚本（无 JS 时退回 V6 排布） |
| `static/fonts/gsdj-serif-display.woff2` | 站名、侧栏作者名用的字体子集（OFL） |
| `static/images/home/` | 首页插画 `hero-wide.webp` / `hero.webp` 与转场用的预模糊版 |
| `static/js/theme-switch.js` | 主题切换补丁：只保留明/暗两态，去掉 1s 点击节流，切换时跳过图片模糊动画 |
| `layouts/search.html`、`assets/js/search.js`、`layouts/index.json` | 站内本地搜索（Fuse.js） |
| `layouts/404.html` | 自定义 404 页 |
| `layouts/partials/post/game-review.html`、`layouts/partials/post/game-radar.html`、`layouts/partials/post/game-review-list.html`、`layouts/shortcodes/game.html`、`layouts/shortcodes/game-gallery.html` | Galgame 作品卡、顶部列表、分段插卡、雷达图与正文图组件 |
| `layouts/_default/list.html` | 文章列表模板（`/posts/` 已关闭，保留备用） |
| `layouts/partials/post/date.html` | 文章页元信息（日期、字数） |
| `themes/reimu/` | 主题本体，不要直接改里面的文件 |
| `themes/PaperMod/` | 旧主题，保留用于回滚 |

> 顶部导航只有首页、搜索、关于。`/archives/` 和 `/tags/` 页面已删除，标签分类法已关闭；分类页仍保留。

## 评论

Reimu 内置 Twikoo 支持，前端脚本 2.0.17 已放在本地
`static/resources/twikoo@2.0.17/`。envId 在
`config/_default/params.yml` 的 `twikoo.envId`，目前留空：
文章页不会加载评论脚本，也不会显示评论区。填上 Netlify 的 functions 地址后，
评论会自动出现。

Twikoo 后端的既定方案是 **Netlify + MongoDB Atlas**（不要走 Cloudflare Workers，
workers.dev 在大陆 DNS 污染不可达，也不支持 SMTP 邮件通知）。

## 上线步骤

见同目录的《部署清单.md》（需要用到你自己的 GitHub / Cloudflare 账号）。

# 找图与配图来源（IMAGE SOURCING）

给发布文章的会话：确定作品后，怎么找官方视觉图/商品图、怎么筛、怎么给用户选、怎么入稿。

## 每篇的工作区

`D:\MDzz\AI\boke\articles\<中文名>\`，完整结构见 `docs/PUBLISHING-NOTES.md`。找图相关：

- `候选/`：`candidates.md`、`selected.md`、原图
- `原图/`：选中的原始图备份
- `超分/`：Real-CUGAN 2x PNG
- `配图/`：最终 WebP（只有它和 `index.md` 进 bundle）

候选、2x、原图、截图都不进 git，也不进 bundle。

## 选源规则

1. **只取同一张官方美术**（KV、包装、官方 CG/截图）的转载；排除同人图、第三方已经 AI 放大/生成的图、带店铺水印或裁切的商品图、NSFW。
2. **日文原版优先**；有日文版图就不要中文版图；没有日文版时才用中文版。
3. **同图多源**按清晰度/干净程度选；官方站有同图时优先官方。不要求追溯到官方原页面。
4. **必须能打开来源页面**；图片搜索的缩略图不算，打不开的不用。
5. 来源只记录在本地候选表；**文章不写图源**（用户决定）。
6. 不下载/不链接游戏资源；只取图片；只取评论需要的少量图，不搬运全 CG、不二次分发图包、不商用。
7. 每槽位 2–5 个候选；候选保留原文件、原尺寸、原比例，不裁切、不设分辨率门槛。

## 来源顺序

官方作品页 → 官方 BOOTH/通贩 → 数据库（VNDB、月幕、Hikarinagi）→ 中文媒体/聚合（Bilibili、Galgame.live 等）→ 图片搜索（只做发现，必须打开原页面拿图）。

站点可达性会变；官方站只试一次，失败换源，不硬试。不要为了找图替用户开代理。

## 图片槽位

| 槽位 | 内容 | 说明 |
| --- | --- | --- |
| `cover.webp` | 页面头图 / 列表封面 | 宽幅或竖幅原图都可以；站点 CSS 自己裁显示，文件不裁 |
| `cover-<id>.webp` | 作品卡封面 | 包装 / masterup；源文件原比例；卡面显示时按卡片尺寸裁切 |
| `01.webp` … | 正文 1–3 张 SFW CG/截图 | 不要角色立绘；原比例 |

选中并超分后转 WebP（2x 原尺寸、不裁切、不缩小），放进 workspace 的 `配图/`；预览/发布时由 `prepare_bundle.py` 复制到 bundle 的 `images/`。

## 流程

1. 开新文章或知道作品名后，默认先找一轮（用户说「先不找图」则跳过）。
2. 按来源顺序找；下载到 `workspace/候选/`，文件名带槽位和编号，例如 `header-01-official-kv.webp`。
3. 生成 `candidates.md` 候选表，字段：编号、槽位、文件、尺寸、格式、大小、来源页、是否官方美术、SFW、备注（低清/裁剪版/水印/日文或中文版）。
4. 把候选表和缩略图给用户看；用户选编号，记录到 `selected.md`。
5. 选中的原始图复制到 `原图/`；按「超分」跑 2x 到 `超分/`；用 `scripts/ci/convert_webp.py` 转 WebP 到 `配图/`。
6. 文章不写图源；候选/超分/原图留在 workspace，不提交。

## 候选表格式

```markdown
| 编号 | 槽位 | 文件 | 尺寸 | 格式 | 来源页 | 官方美术 | SFW | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | header | header-01-official-kv.webp | 1920×1743 | webp | https://... | 是 | 是 | 竖幅原图 |
| C1 | cover | cover-01-official-masterup.jpg | 1200×1200 | jpg | https://... | 是 | 是 | 包装/masterup |
| B1 | body | body-01-vndb.jpg | 1280×720 | jpg | https://... | 是 | 是 | VNDB sexual=0 |
```

## 超分（已确认，2026-11-27）

工具：

```text
D:\MDzz\tool1\Waifu2x\waifu2x-extension-gui\realcugan-ncnn-vulkan\realcugan-ncnn-vulkan_W2xEX.exe
```

参数：`-s 2 -n 1 -m models-pro -g 0`。干净无损原图可改 `-n -1`；4x 前先单张试跑并确认（models-pro 的 3x/4x 档位少）。

输出：文章的 2x 放 `workspace/超分/`，PNG、保持原文件基名（扩展名换成 `.png`）；不覆盖原图。单张临时测试可用 `D:\MDzz\AI\Claude workplace\waifu2x-output\`。

校验：退出码 0，输出尺寸 = 原图 ×2；Python 必须用 `C:\Users\shiki\miniconda3\python.exe`。

已实测：1200×630 → 2400×1260；700×496 → 1400×992；1280×720 → 2560×1440。备选引擎（不默认）：waifu2x cunet 更软，Real-ESRGAN animevideov3 更锐但易过硬。

## 失败与边界

- 没有可用图：告诉用户，不擅自开代理。
- 只有裁剪版/水印图：标注后给用户选；不自行修补、不去水印。
- 只有低清图：按 2x 方案处理；源文件不裁切、不缩图（显示裁切由 CSS）。
- 只有中文版：确认没有日文版后再用。
- 官方/非官方都不可达：报告试过的渠道，不硬试。
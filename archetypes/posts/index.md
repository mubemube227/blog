---
title: "【文章标题】"
date: {{ .Date }}
draft: true
categories: ["Galgame"]   # 非 Galgame 改成 ["游戏"]
# BGM 默认必填：workspace 根目录只放一个 mp3，发布时复制为 static/audio/<slug>/bgm.mp3。
# 用户明确豁免时可整段删除。
bgm:
  title: "【曲名】"
  artist: "【作者】"
cover: cover.webp
toc: false
# A 单作品 / B 多作品置顶：top；C 多作品分段：sections
review_layout: top
games:
  - id: game-id
    title: "【作品名】"
    original_title: "【原名】"      # 没有就删掉
    original_title_lang: ja         # 英文用 en
    tags: ["ADV", "【标签】"]
    studio: "【社团】"
    studio_label: 社团              # 可选；非社团写「工作室」等
    release: "【YYYY-MM-DD】"
    score: 8.0                      # 0–10；不确定就删掉，不要写中文
    cover: cover-game-id.webp       # 作品卡封面
    radar:                          # 可选；非 Galgame 可整段删除
      story: 8
      character: 8
      music: 8
      art: 8
---

<!-- 模板说明：C 版式在每部作品正文开头写一行 game 标记（发布前由脚本转换）；A/B 不需要。 -->

正文从这里开始写。

{{< game-gallery >}}
![说明](01.webp)
{{< /game-gallery >}}
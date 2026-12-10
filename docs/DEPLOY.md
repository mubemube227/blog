# 部署清单：把博客发布上线

站点已经换成 Reimu 主题并在本地构建验证通过。剩下三步需要用到你自己的账号，
我没法替你操作，但每一步都写清楚了；卡在哪一步喊我，我陪你一起弄。
全部免费。

---

## 第一步：把源码推到 GitHub

1. 登录 GitHub（你的账号 mubemube227），新建一个仓库
   - 仓库名建议：`blog`
   - 选 **Public**（公开仓库构建额度更宽裕；博客内容本来就是公开的）
   - 不要勾选 "Add a README"，建一个空仓库
2. 在你电脑上进入博客源码目录，执行：
   ```
   git remote add origin https://github.com/mubemube227/blog.git
   git branch -M main
   git push -u origin main
   ```
   （如果仓库已经连过 origin，只需要 `git push`）

> 日常发布只需要 Git；Hugo 和 Dart Sass 只在本地预览/构建时需要。

## 第二步：Cloudflare Pages 上线

1. 注册/登录 Cloudflare（免费账号即可）：https://dash.cloudflare.com
2. 左侧 **Workers & Pages** → **Create** → **Pages** → **Connect to Git**
3. 授权并选择第一步的 `blog` 仓库
4. 构建设置这样填：
   - Framework preset（框架预设）：**Hugo**
   - Build command（构建命令）：`hugo --gc --minify`
   - Build output directory（输出目录）：`public`
   - Environment variables（环境变量）加一条：`HUGO_VERSION` = `0.170.1`
5. 点 **Save and Deploy**，等 1~3 分钟，部署成功后会得到一个默认地址，
   形如 `https://blog-xxxx.pages.dev` —— 先打开确认能看
6. 正式地址已提前填好：`hugo.toml` 里的 `baseURL` 是
   `https://revue-starlight.cv/`，这一步不用改；`https://blog-7as.pages.dev` 保留为备用地址

> **关于 SCSS**：Reimu 用 SCSS，需要 Dart Sass。Cloudflare Pages 的构建镜像
> 自带 Embedded Dart Sass（官方文档列出的版本是 1.62.1），所以默认构建命令
> 通常可以直接用。如果构建日志报 `TOCSS-DART` / `You need to install Dart Sass`，
> 到 Pages 项目 Settings → Builds & deployments 里检查构建系统版本，
> 或在构建命令里先安装 Dart Sass。

## 第三步：接上 Twikoo 评论（可稍后做）

评论区前端已经接好，只差一个后端。按项目既定方案走 **Netlify + MongoDB Atlas**，
不要用 Cloudflare Workers（workers.dev 在大陆 DNS 污染不可达，也不支持 SMTP 邮件通知）。

1. 按官方仓库 `twikoojs/twikoo-netlify` 部署到 Netlify，接 MongoDB Atlas
2. 部署完成后会得到一个地址，形如
   `https://你的站点名.netlify.app/.netlify/functions/twikoo`，这就是 envId
3. 打开 `config/_default/params.yml`，在 `twikoo.envId` 后面填上这个地址，
   `git push` 一次，评论区就活了
4. **邮件通知**：在 Twikoo 配置里填发信邮箱的 SMTP 信息
   - 用 QQ 邮箱的话：服务器 `smtp.qq.com`，密码栏填 QQ 邮箱的**授权码**
     （在 QQ 邮箱网页版 设置 → 账户 里开启 IMAP/SMTP 后生成）
   - ⚠️ 授权码直接填在 Netlify / Twikoo 的后台里，**不要发到聊天里**
5. **管理员密码**：评论区部署好后，第一次打开评论区的设置面板时设置，
   之后用它登录管理评论（删评论、看访客邮箱等）

> 在第三步完成之前，`twikoo.envId` 留空，文章页不会加载评论脚本，也不会显示
> 评论区，阅读不受影响。填上 envId 后评论会自动出现；想彻底关闭评论，
> 把 `config/_default/params.yml` 里的 `twikoo.enable` 改成 `false`。

---

## 完成标准

- [ ] 打开 pages.dev 地址，首页显示标题画面（插画 + 竖排站名 + 右下菜单），点「开始阅读」能看到文章列表
- [ ] 点进文章，排版正常、图片（如有）能显示
- [ ] 搜索页能搜到文章标题
- [ ] （接 Twikoo 后）文章下能发表评论，且你能收到邮件通知

## 以后想升级时（不急）

- 换掉占位横幅：用 1920×600 左右的横图替换 `static/images/banner.svg`；头像在
  `static/avatar/avatar.png`（透明线稿，512×512，细灰描边），可直接替换（建议 512×512）
- 换掉标签页图标：替换 `static/favicon.ico`（建议 16–256px 多尺寸透明 ICO；16/32 可保留 1px 描边）
- 给每篇文章加封面：在 front matter 写 `cover: /posts/<slug>/images/cover.webp`（旧的扁平文章仍可用 `/images/...`）
- 想要自己的域名：买 .com（约 ¥80/年）后在 Cloudflare Pages 里一键绑定
- 图片变多了：把图片迁到 Cloudflare R2 免费图床，文章里改图片链接即可
- 嫌国内速度不稳：整站是静态文件 + Markdown 源码，可整体搬到香港/国内托管，内容零返工

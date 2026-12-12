# 机器人技术日报 · GitHub Pages

基于 Jekyll 构建的中文技术日报，关注 SLAM、机器人控制、强化学习、VLA 和跨领域的 AI 作品与实践。

## 在线地址

- 自定义域名：`https://daily.helywin.com/`
- GitHub Pages 默认地址：`https://helywin.github.io/daily/`

## 内容结构

- `_posts/`：每日技术简报
- `_layouts/` 和 `_includes/`：页面模板、每期选读与归档条目
- `assets/`：样式、阅读与检索脚本，以及附带 OFL 许可的 Noto Serif SC 界面字子集
- `robotics-brief-task-spec.md`：每日选题、核验、写作和归档规范
- `robotics-brief-covered-items.md`：历史选题与更新记录
- `.github/workflows/pages.yml`：GitHub Pages 自动部署
- `CNAME`：自定义域名声明

历史日报由聊天导出的 Markdown 自动拆分并恢复标题、列表和章节层级。后续日报直接保存为 `_posts/YYYY-MM-DD-robotics-brief.md`。

首页和归档从 `## 1. 项目名：具体发现` 提取当期主题。新稿有合适的 AI 选题时，使用 `## AI 作品与实践`，每件作品用 `### 作品名：具体发现` 开头。首页选读链接到第一件作品，全文搜索可以定位到每一件。没有合适的内容就省略这一节。旧稿的标题与链接无需改动。

## 搜索和同题阅读

从搜索页选领域和问题，点项目名看日报摘录和出处。“对照阅读”会固定当前作品，再点另一项或选“换一组”即可换对照。可以直接收藏这组对照的地址。搜关键词时，空格分隔的词须在同一期出现。结果按时间段分批加载，每批优先展示标题和正文中最匹配的段落，日期链接和旧的 `/search/?q=...` 仍然可用。

日常只写当天 Markdown。可选的 `related` 说明见选题规范。构建脚本根据每节标题和正文里的线索找同题工作，正文底部的“同题阅读”可直接进图谱。归入同一个问题只表示可以对照阅读，不代表两项工作存在引用、继承或复现关系。没有可靠线索的段落依然可以全文检索。

## 本地预览

使用 Jekyll 和 Python 3.10 以上版本。索引脚本只用 Python 标准库，在 Jekyll 生成页面后运行，使用页面里的实际锚点。

```bash
bundle install
bundle exec jekyll build
python tools/build_index.py
bundle exec jekyll serve --skip-initial-build
```

浏览器打开 `http://127.0.0.1:4000/`。

也可以生成一份能直接双击打开的离线站点。在安装依赖后运行以下命令。

```bash
bundle exec jekyll build
python tools/preview.py
```

打开 `preview/index.html` 或 `preview/search/index.html`。移动到其他设备时保留整个 `preview/` 文件夹。离线导出会运行同一套索引脚本、改写站内链接并内嵌界面字体。站内搜索和图谱可以离线使用，外部论文和仓库仍需联网。

## 增量更新

- `tools/build_index.py` 用上次构建的 Git 提交和本地未提交改动定位新增、修改、删除的日期。已知变更日期时可在新一轮 Jekyll 构建后运行 `python tools/build_index.py --dates 2026-12-12`。没有缓存时先做一次完整构建。
- 保留 `.daily-cache/data.sqlite` 和 `_site/lookup/`。前者只用于构建，后者是浏览器按需读取的静态文件。Pages 工作流配套缓存这两项。缓存缺失、生成中断或索引格式和归类规则变化时会重建。找不到上次的提交时才退回逐日核对文件指纹。
- 按 64 个自然日分段，查询只读涉及的词、时间段和命中章节。新增一期只更新所在段、对应词的目录和相关问题。历史补发或撤稿还可能调整相邻段的链接。问题入口只取少量代表作和近期作品，早期资料分段向前翻。索引不计算所有作品之间的两两相似度。
- 首屏不会取回全部命中项。看完全部结果所需的时间、历史文件占用、Jekyll 整站构建和 Pages 打包传输仍和实际数据量有关。旧版整站正文文件 `search.json` 已停止生成。
- 运行 `python tools/test_index.py` 检查增删改、历史回补、同题校验、中文位置和中断恢复。

向 `master` 推送会触发 GitHub Pages 发布。

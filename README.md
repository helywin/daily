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

## 本地预览

```bash
bundle install
bundle exec jekyll serve
```

浏览器打开 `http://127.0.0.1:4000/`。

也可以生成一份能直接双击打开的离线站点。在安装依赖后运行以下命令。

```bash
bundle exec jekyll build
python tools/preview.py
```

打开 `preview/index.html`，移动到其他设备时保留整个 `preview/` 文件夹。脚本仅在本地副本中转换站内链接、内嵌界面字体和搜索数据，正文中的外部来源仍需联网。线上索引仅在执行搜索时加载。

向 `master` 推送会触发 GitHub Pages 发布。

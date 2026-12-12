---
name: "机器人技术日报"
description: "以当期第一篇研究开篇，沿着光纹选读其余章节。"
colors:
  accent: "#884317"
  accent-night: "#f4b87f"
  paper: "#f2f0e8"
  paper-night: "#102023"
  ink: "#182c2d"
  ink-night: "#f6eee0"
  copy: "#2a3c3b"
  copy-night: "#d2dbd6"
  quiet: "#51615e"
  quiet-night: "#a7bab6"
  line: "#243f4038"
  line-night: "#c0e2dd36"
  well: "#e7e8df"
  well-night: "#192e31"
  tint: "#e7ba8273"
  tint-night: "#efae7045"
  pearl: "#3b737e"
  pearl-night: "#b0e4fb"
  gold: "#ad5919"
  gold-night: "#ffa856"
  glow: "#b6ced34f"
  glow-night: "#79aba61a"
typography:
  project:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(3rem, 5.55vw, 5.8rem)"
    fontWeight: 400
    lineHeight: 1.1
    letterSpacing: "-.025em"
  finding:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(1.8rem, 2.65vw, 2.75rem)"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: ".018em"
  dek:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(1rem, 1.27vw, 1.24rem)"
    fontWeight: 400
    lineHeight: 1.95
  chapter:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(1.13rem, 1.54vw, 1.52rem)"
    fontWeight: 400
    lineHeight: 1.4
  title:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(1.25rem, 1.72vw, 1.65rem)"
    fontWeight: 400
    lineHeight: 1.6
  body:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "clamp(1.16rem, 1.44vw, 1.36rem)"
    fontWeight: 400
    lineHeight: 1.98
  heading:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "1.55em"
    fontWeight: 400
    lineHeight: 1.57
  summary:
    fontFamily: "\"PingFang SC\", \"Microsoft YaHei\", system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.87
  label:
    fontFamily: "\"Daily Serif\", Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "1.06rem"
    fontWeight: 400
    lineHeight: 1.4
    letterSpacing: ".1em"
  jump:
    fontFamily: "\"Daily Serif\", Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: "1.07rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: ".08em"
  toc:
    fontFamily: "Georgia, \"Iowan Old Style\", \"Songti SC\", \"Noto Serif CJK SC\", \"Source Han Serif SC\", SimSun, serif"
    fontSize: ".935rem"
    fontWeight: 400
    lineHeight: 1.76
  code:
    fontFamily: "\"SFMono-Regular\", Consolas, \"Liberation Mono\", monospace"
    fontSize: ".86em"
    fontWeight: 400
    lineHeight: 1.75
rounded:
  square: "0px"
spacing:
  edge: "clamp(1.375rem, 3.5vw, 5rem)"
  navigation: "clamp(1.3rem, 2.8vw, 3.125rem)"
  issue: "clamp(1.4rem, 3vw, 3.5rem)"
  column: "clamp(2.25rem, 4vw, 4.5rem)"
  paragraph: "1.18em"
components:
  navigation:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
  navigation-current:
    textColor: "{colors.accent}"
  theme-toggle:
    width: "2.75rem"
    rounded: "{rounded.square}"
    textColor: "{colors.ink}"
  read-issue:
    textColor: "{colors.accent}"
    typography: "{typography.jump}"
  read-issue-hover:
    textColor: "{colors.ink}"
  chapter-link:
    textColor: "{colors.ink}"
    typography: "{typography.chapter}"
    padding: ".6rem 0"
  issue-row:
    textColor: "{colors.ink}"
    typography: "{typography.title}"
    padding: "2rem 0 2.2rem"
  search-field:
    textColor: "{colors.quiet}"
    rounded: "{rounded.square}"
  toc-link:
    textColor: "{colors.quiet}"
    typography: "{typography.toc}"
    padding: ".5rem .3rem"
  toc-link-current:
    textColor: "{colors.accent}"
  reading-options:
    textColor: "{colors.ink}"
    backgroundColor: "{colors.paper}"
    width: "13.5rem"
    padding: ".5rem .85rem"
  inline-code:
    backgroundColor: "{colors.well}"
    typography: "{typography.code}"
    padding: ".15em .26em"
---

# Design System: 机器人技术日报

## Overview

**Creative North Star: "内海日报"**

沿用「内海」阅读页的宋体、纸色和书脊。翻到新一期，先看到当天研究的题目和说明。页首的青金色细线从选题之间穿过，随期日改变弧度。

进入正文，读者靠章节标题、细线和留白辨认层次。日期留在左侧，右侧目录标出读到的章节。

**Key Characteristics:**

- 日间暖瓷白，夜间深青。
- 项目名与研究结论分行，长标题自然换行。
- 光纹停在篇首，正文保持静止。

## Colors

琥珀色用于阅读入口、正文链接、当前章节和键盘焦点。选区与搜索命中共用半透明的浅色底。青色和金色只画篇首光纹。

标题用墨色，正文稍淡，日期、列表摘要和目录退一层。表头和代码共用一档底色。带 `-night` 的颜色对应同一用途的夜间值。

## Typography

站名、导航和阅读入口优先用本地 Daily Serif。项目名、导读和正文用 Georgia 搭配可用的中文宋体。列表摘要和表格用黑体，代码用等宽字体。

首页项目名过长时缩小字号。标题不能拆分时按原文排版，允许换行。正文默认接近两倍行高，二、三级标题随正文字号缩放。窄屏（≤ 54rem）默认正文为 1.125rem，行高 1.92。

## Layout

- 篇首宽度取 84% 与 80rem 中较小值，左栏占 50%，右栏占 44%。标题下的说明和日期向右缩进 7%。近期日报和归档收窄至 76%，最宽 69rem。
- 宽屏阅读区中栏最宽 46rem，两侧放竖排日期和目录。中等屏幕（68.01–86rem）中栏上限改为 61%。再窄（≤ 68rem）收起书脊，目录和字号设置贴在正文上沿。
- 篇首在 54rem 及以下改为单栏，选题接在导读之后。列表将日期和箭头移到标题上方。42rem 及以下，启用脚本时主导航折入菜单。

## Elevation & Depth

纸面没有投影。分隔线划开各期与章节，目录和阅读设置沿用纸色。设置浮层仅用细框标出边界。

## Shapes

输入框和按钮用直角。搜索框只留底线，获得焦点后变为琥珀色。箭头、放大镜和日月图标都用细线勾勒。

## Components

- **篇首**　首页取第一条编号研究作标题，旧稿缺少该标题时沿用期名。文章页以期日开篇，选读从第一条开始。悬停或聚焦某条时，相邻两束光纹保留原亮度，其余淡出。
- **期目**　近期日报、归档和搜索结果共用日期、标题与摘要。整行可点，搜索结果优先跳到匹配章节。
- **阅读工具**　目录随滚动标出当前章节。Aa 面板提供宋体、黑体和三档字号，选中项有琥珀色下划线。宽表格与代码块在正文栏内单独滚动。
- **主题切换**　初次跟随系统，手动选择后优先使用保存的主题。浏览器支持时，纸色沿斜向切换。开启减少动态效果后直接切换。

## Do's and Don'ts

- **Do** 保留项目名、原有编号和章节链接，长标题允许换行。
- **Do** 为正文链接保留下划线，为键盘焦点保留清晰的轮廓或底线。
- **Don't** 不要给每一期另加卡片底色、圆角或投影。
- **Don't** 不要把篇首的光纹铺到正文，也不要让它循环播放。

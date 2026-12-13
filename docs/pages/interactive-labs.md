# 交互式实验室

仓库根目录的 `index.html` 供本地双击使用。GitHub Pages 的学科首页链接到 `labs/`，每个模拟器有独立的静态地址，章节阅读页还可以在正文中加载它。

## 新增一个实验

1. 在计算机组成原理、计算机网络、算法、AI 或云原生的数据库与中间件笔记所在目录保存单文件 HTML，也可统一放在 `simulators/`。使用与所有其他实验不同的文件名，例如 `09_packet_forwarding.html`。样式、脚本和数据应随文件离线可用。
2. 在 HTML 头部写明标题和模块，并关联 Markdown 源文件。填写 `lab-summary` 为首页和实验目录提供一句推演说明。若当前目录恰好只有一篇笔记，编号文件可省略 `lab-note`。组成原理模拟器的模块标签直接取自实际 Tab。

```html
<title>分组转发 · 计算机网络</title>
<meta name="lab-note" content="分组转发.md">
<meta name="lab-tags" content="最长前缀匹配,下一跳,转发表">
<meta name="lab-summary" content="逐步匹配目标地址前缀，查看最终选出的下一跳。">
<meta name="lab-order" content="9">
```

3. 若文件统一放在仓库的 `simulators/` 中，使用相对于 HTML 的 `lab-note` 指回所属学科的笔记。学科由笔记路径决定。未编号的文件须同时提供 `lab-note` 和排序用的 `lab-order`。
4. 自定义图表应使用 `html[data-theme="dark"]` 定义暗色样式。构建时会加入主题同步脚本，采用阅读页当前的 `data-theme`，并监听切换。独立打开时跟随站点保存的 `learning-notes-theme` 或系统偏好。已有组成原理模拟器同时内嵌该脚本，可在本地独立运行。
5. 运行 `python -B docs/pages/interactive_labs.py` 更新根目录离线导航，再运行 `python -B docs/pages/build_site.py --output docs/site` 生成发布站点。在站点中打开对应笔记，切换深浅色，并从笔记入口打开实验，操作其中的控件。

当实验的 `lab-note` 对应首页精选或工程实战归档中的案例时，该卡片自动显示「交互现场」入口。

实战归档可在 `shared/practice-archive.json` 中用 `lab_section` 指定关联笔记的二级标题。实战卡片的阅读入口会直接打开该小节，正文在小节内提供「打开交互演示」链接，实验在独立页面运行。

# 学习笔记阅读页面

## 全站搜索、精选复盘和实验室

站点首页保留十个学科入口，可直接进入精选工程复盘和交互式实验室。顶部的全站搜索支持 Ctrl+K 或 Cmd+K，用方向键选择结果，按 Enter 打开。首次搜索时，浏览器从同一站点加载静态索引。索引来自已发布的笔记正文、源码用例、资料目录和实验模块，二进制附件按条目信息检索。

精选栏目由 [featured.json](shared/featured.json) 维护。每项指定仓库中的笔记路径、学科、展示标题和摘要，构建时解析为站内阅读地址。实验室的命名、嵌入和主题约定见[实验接入规范](interactive-labs.md)。在本地可直接打开[实验导航](../../index.html)。

「全部实战」从 [practice-archive.json](shared/practice-archive.json) 配置的目录递归读取 Markdown，并合并各学科的单篇记录。新增笔记可放进已登记目录，也可在 `notes` 中登记原路径和分类。`titles` 可指定归档标题，`exclude` 用于略过占位或介绍性文档。构建自动合并正文相同的记录，优先使用站内阅读地址，并用实际收录数更新首页入口。

构建后运行 `python -B docs/pages/check_site_links.py docs/site`，核对发布文件、章节锚点、搜索路由和指回本仓库的文件链接。

面向 `main` 的拉取请求和提交会重新构建站点，再检查资源与链接，并用 Chrome 打开所有生成页面和搜索索引中的阅读入口。检查覆盖桌面与窄屏下的横向溢出、空白页、图片和脚本异常。推送到 `main` 后，检查通过的构建才会部署到 GitHub Pages。本地可运行 `node docs/pages/check_site_rendering.cjs docs/site` 复现浏览器检查，Chrome 安装在自定义目录时可设置 `CHROME_BIN`。

[学习首页](https://scpcddk.github.io/Learning-Notes/) · [数学科目页](https://scpcddk.github.io/Learning-Notes/math/) · [高等数学](https://scpcddk.github.io/Learning-Notes/calculus/) · [线性代数](https://scpcddk.github.io/Learning-Notes/linear-algebra/) · [离散数学](https://scpcddk.github.io/Learning-Notes/discrete-math/) · [算法](https://scpcddk.github.io/Learning-Notes/algorithms/) · [编程语言](https://scpcddk.github.io/Learning-Notes/programming-languages/) · [Linux](https://scpcddk.github.io/Learning-Notes/linux/)

网站首页展示仓库根目录的知识板块。数学科目页可以直接进入高等数学、线性代数、离散数学和[概率论与数理统计](https://scpcddk.github.io/Learning-Notes/probability-statistics/)。编程语言按 C/C++、Java 和 Python 阅读。算法和 Linux 有各自的阅读页。[云原生](https://scpcddk.github.io/Learning-Notes/cloud-native/)、[前端基础](https://scpcddk.github.io/Learning-Notes/front-end/)和[通识与拓展](https://scpcddk.github.io/Learning-Notes/general-studies/)按学习板块组织笔记。[学习计划](https://scpcddk.github.io/Learning-Notes/learning-plans/)按当前状态分类。

[软件工程与计算机基础](https://scpcddk.github.io/Learning-Notes/software-engineering/) 包含[计算机组成原理](https://scpcddk.github.io/Learning-Notes/computer-organization/)、[计算机网络](https://scpcddk.github.io/Learning-Notes/computer-networking/)、[软件测试](https://scpcddk.github.io/Learning-Notes/software-testing/)和[软件需求与分析](https://scpcddk.github.io/Learning-Notes/software-requirements/)。章节笔记、课件和习题按原目录归类，科目页可通过面包屑返回板块目录。

AI 通过 `/ai/` 进入完整阅读页，收录基础知识、Agent、实践记录、提示词模板和错题与易错点，支持 Markdown 与 Python 源码阅读。首页 AI 卡片与阅读页共用总封面。[AI 阅读页说明](ai/README.md)

访客可从仓库 README 进入 [数学导航](../../数学/README.md) 或 [算法导航](../../算法/README.md)，选择内容后打开在线阅读页。

## 文件布局

页面相关文件集中在 `docs/pages`，数学、算法、Linux 目录保留原笔记、课件和习题。`docs/README.md` 用于仓库介绍，`docs/assets` 保存介绍配图，`docs/pages` 维护阅读网站。

| 位置 | 内容 |
| --- | --- |
| [build_site.py](build_site.py) | 各科目共用的生成、资源打包与链接检查入口，篇目配置也在此维护 |
| [index.html](index.html) | 一级板块与科目目录共用的导航模板，包含专用样式 |
| [shared/](shared/) | 全站设计规则与主题设置脚本；构建时内嵌到各页面，离线阅读无需额外文件 |
| [software-engineering/](software-engineering/README.md) | 软件工程与计算机基础的板块说明、总封面与提示词；首页与板块目录共用 |
| [computer-organization/](computer-organization/README.md)、[general-studies/](general-studies/README.md) | 计组科目页与通识板块的封面、提示词 |
| [probability-statistics/](probability-statistics/README.md)、[numerical-analysis/](numerical-analysis/README.md) | 数学目录中的概率统计与数值分析封面及提示词 |
| [calculus/](calculus/) | 高等数学模板、精要内容、生成的离线页与图片、公式组件 |
| [linear-algebra/](linear-algebra/) | 线性代数模板、生成的离线页与图片、公式组件 |
| [discrete-math/](discrete-math/) | 离散数学模板与封面；构建时直接读取数学目录的 Markdown 和 PDF |
| [algorithms/](algorithms/) | 算法阅读模板与封面；课程、专题、源码、题单、课件统一生成 |
| [linux/](linux/) | Linux 阅读模板与封面；沿核心知识、Shell.md、补充理解、习题组织内容 |
| [programming/](programming/) | 编程语言共用阅读模板、四张封面及提示词；自动收录各语言目录的笔记、图解与资料 |
| [cloud-native/](cloud-native/) | 云原生封面、提示词与说明；与编程语言共用阅读模板，按原目录自动收录 |
| [learning-plans/](learning-plans/) | 学习计划阅读页说明与唯一总封面；按计划状态组织目录并保留原文任务记录 |
| [front-end/](front-end/) | 前端基础阅读页说明、总封面与板块封面；自动收录原笔记，每个板块保留待学目录 |
| [ai/](ai/README.md) | AI 阅读页说明、首页与阅读页共用的总封面及最终提示词 |
| [vendor/](vendor/README.md) | Mozilla PDF.js 5.4.624 官方发行包及许可证 |

每页专用的样式和交互代码并入对应 HTML 模板，不再另设科目生成脚本。全站共用的配色、字号、间距、卡片和导航规则集中在 `shared/design-system.css`，主题设置集中在 `shared/theme.js`；统一构建脚本把它们内嵌到目录页和所有阅读页，包括高等数学与线性代数的离线 HTML。第三方公式组件与 PDF 阅读器保持原有资源结构和许可证。

## 页面设计

目录页与阅读页统一使用米白背景、墨绿强调色、衬线标题和无衬线正文。卡片使用一致的圆角、边框和留白，封面保持完整比例。阅读正文桌面为 16px、手机为 15px；代码与宽表格在各自区域内滚动。

所有阅读页在 840px 及以下使用抽屉目录，桌面侧栏统一为 256px。首页与各科目目录也提供主题切换，同一站点下的主题选择互通；未手动选择时跟随系统，浏览器禁止存储时仍可切换。键盘焦点、减少动画设置与打印样式保留。

修改全站风格时先更新 `shared/`，再运行下述构建命令；不要直接编辑 `docs/site`。原 HTML 图解和第三方 PDF 阅读器保留自身布局。

## 生成与发布

在仓库根目录只需运行：

~~~powershell
python -m pip install markdown-it-py==4.0.0 Pillow==12.2.0
python docs/pages/build_site.py --output docs/site
~~~

统一脚本先更新高等数学和线性代数的离线 HTML，再打包各板块的在线站点。已收录笔记之间保留站内跳转，其他原笔记入口链接到 GitHub，最后检查页面和资源链接。

封面源文件使用无损 WebP 保存，转换前后逐像素一致，提示词和历史封面版本保留。构建同时支持 PNG 与 WebP 源图，自动生成 480、960、1440px 的展示版本，浏览器根据显示宽度与像素密度选择尺寸。图片文件名带有原图内容指纹，更新封面后会自动使用新地址。首屏封面优先加载，目录中其余封面延迟加载并异步解码，减少首屏下载量与解码阻塞；无需手工维护展示尺寸。

[发布工作流](../../.github/workflows/pages.yml) 先检查 Markdown 表格是否有被截断的单元格，再运行站点测试和 AI 流式练习测试。检查读取仓库源文件，测试只在临时目录生成样例。检查和构建均通过后才部署，失败时线上继续使用上次发布的版本。

可在仓库根目录运行相同的发布前检查：

~~~powershell
python -m pip install markdown-it-py==4.0.0 Pillow==12.2.0 httpx==0.28.1
python -B docs/pages/check_markdown_tables.py
python -B -m unittest discover -s docs/pages
python -B -m unittest discover -s "AI/AI实践记录"
~~~

课件按原目录收录。PDF 和已生成 PDF 阅读版的 Office 资料支持在线阅读。课件的原文件与历史版本可在仓库查阅。

## 本地阅读

高等数学与线性代数可直接打开各自目录中的速查笔记.html；单独复制时携带该科目完整文件夹，正文、搜索和公式不依赖网络。离开仓库后，“查看 Markdown 原笔记”等仓库链接不保证存在。

在仓库根目录运行以下命令，会根据原笔记生成或重新生成 `docs/site`，并启动本地预览。首次使用需先安装上文列出的依赖：

~~~powershell
python docs/pages/build_site.py --output docs/site --serve
~~~

然后在浏览器访问 [本地网站](http://127.0.0.1:8768/)。阅读期间保持终端运行，结束时按 `Ctrl+C` 停止预览。

`docs/site` 是可以重新生成的本地副本。清理它不会删除原笔记、原课件，也不会删除 GitHub Pages 上已发布的网站；以后需要本地阅读时，重新运行上述命令即可恢复。

PDF 阅读器需要 HTTP 服务。`--serve` 会在构建后启动本机预览，并设置 PDF.js 所需的模块脚本类型，避免 Windows 文件关联导致 `.mjs` 无法载入。可用 `--serve 8772` 更换端口。

离散数学收录 15 份课堂课件、9 份个人笔记与练习、2 份历年试卷。PDF 可在线翻页、搜索、缩放、打印、下载并记住上次页码。历年试卷默认打开 OCR 可搜索版，页面另设原扫描件入口。已有答案的 Markdown 习题提供折叠解析。

封面使用内置 imagegen 生成，图的结点与边、集合交叠与树形结构体现离散数学主题，最终提示词保存在 [discrete-math-hero.prompt.txt](discrete-math/discrete-math-hero.prompt.txt)。

算法页的九个课程章节直接打开对应的 PDF 课件。阅读器支持翻页、缩放、搜索和下载。侧栏也收录竞赛专题、源码、题单和补充资料，补充资料按文件内容去重。

算法封面使用内置 imagegen，采用用户选定的第一张立体排序柱、二叉树与状态网格图：[封面](algorithms/algorithms-hero.webp) · [提示词](algorithms/algorithms-hero.prompt.txt)。

首页根据仓库一级目录生成知识板块，排除隐藏目录和 docs；新增一级知识板块后也会生成相应目录入口。发布工作流在 main 更新后统一重新构建。源码目录的位置不改变公开站点地址，首页和各科目的 URL 保持不变。

## Linux 阅读页

Linux 沿用原笔记目录：核心知识、根目录的 Shell.md、补充理解、习题。当前阅读页包含 8 篇 Markdown 笔记与习题，同目录新增的 Markdown 和 HTML 文件也会在构建时收录。

与线性代数一致，每篇现有笔记提供“精要速查 / 完整笔记”切换，并记住浏览器中的阅读模式。完整笔记从 Linux 目录的 Markdown 生成；[精要速查.md](linux/精要速查.md) 单独整理方法、要点和易错点，不截断原文。习题速查展示复习范围与作答建议，完整笔记保留全部题目、默认折叠的参考答案及练习后的补充笔记。

《命令大全》的精要模式整合命令分类卡片，支持按命令、用途和参数检索；卡片的描述、语法、参数及完整用法锚点均从同一份 Markdown 自动生成。点击“阅读完整用法”会切换到完整模式并定位到相应命令。原 `Linux/核心知识/知识图谱.html` 保留在笔记目录中，网站不再单独展示重复入口；已有 `#command-map` 地址转到命令大全的精要模式。

侧栏支持按分类和全文关键词筛选，正文提供本篇目录、代码复制、相邻笔记、深色模式与打印。模式切换、本篇锚点、卡片跳转与 Markdown 原笔记入口分别保留。

Linux 不使用数学公式转换，确保 `$name`、`$?` 等 Shell 内容按原文展示。源 Markdown 仍在 Linux 目录维护，构建脚本统一生成 `/linux/` 阅读入口，并将首页 Linux 板块替换为带封面的阅读卡片。

封面通过内置 imagegen 生成，保留 Tux 企鹅特征，配合终端、文件夹与服务器元素；材质和配色与既有科目封面保持一致：[封面](linux/linux-hero.webp) · [提示词](linux/linux-hero.prompt.txt)。

## 编程语言阅读页

访问 `/programming-languages/` 选择语言，再进入 `c-cpp/`、`java/`、`python/`。页面模板、配图和提示词位于 `docs/pages/programming`；本地生成站点统一放在 `docs/site`，该目录不提交到 Git。GitHub Actions 使用同一命令生成和发布。

正文从仓库的 `编程语言/` 目录读取，不复制维护另一套 Markdown。构建会自动扫描语言子目录及其全部层级，按原目录分组收录 Markdown、HTML 图解、PDF 和 Office、ZIP 资料；空笔记显示“待补充”。新增语言子目录也会自动生成入口，未知语言暂时沿用编程语言总封面。

Java 和 Python 采用“语言总览 → 学习板块 → 笔记”的三级阅读结构。Java 总览只展示 Java基础语法、MyBatis、Spring、实战日志四个板块；Python 按原目录展示基础语法、后端、环境与依赖管理、习题、课件。进入板块后才展开该板块的子目录和笔记，侧栏同步只展开当前板块，面包屑与返回入口保留层级。全文搜索仍覆盖该语言的全部笔记，可直接打开其他板块中的匹配内容。C/C++ 的文件较少，保持直接阅读。

MyBatis 板块按当前目录展示知识笔记与 `MyBatis实践记录/`，错题本位于实践记录内；基础篇辅助理解的错题链接同步指向该位置。

修改已有笔记、新增 Markdown 或新增语言目录后，提交并推送到 `main`，自动构建成功即可更新网站，无需逐篇修改章节配置。阅读入口和正文锚点由相对路径生成；已登记在 `build_site.py` 的 MyBatis 错题本与学习计划迁移会将旧入口、章节锚点和上次阅读记录映射到新位置。其他文件更名或移动时应同步维护迁移表。

阅读页支持按类型和全文关键词筛选、目录速览与完整笔记切换、代码高亮和复制、本篇目录、相邻笔记、深色模式、打印，以及浏览器内的上次阅读记录。目录速览直接使用原文章节标题，不自动编写精要摘要。代码中的 `$`、`#{}`、`${}` 等按原文展示。

现有 Markdown 互链转为站内阅读入口，配图随站点打包。HTML 图解在隔离的 iframe 中展示，PDF 使用已有 PDF.js 阅读器，Office 与 ZIP 资料提供 GitHub 原文件入口。PDF 和图解推荐通过本地 HTTP 预览阅读。

四张封面使用内置图像生成工具制作，与数学页面保持同一视觉风格；Java 使用用户选定的第一版。查看 [封面与最终提示词](programming/阅读资源/README.md)。

自动收录与 Markdown 渲染的回归检查：`python -m unittest discover -s docs/pages -p test_programming.py`。检查新增、修改和移除笔记，新增语言，站内锚点、跨语言链接、配图、空笔记，以及代码中的特殊字符。

## 云原生阅读页

访问 `/cloud-native/`，首页展示 Docker、DevOps、数据库与中间件、运维与服务部署、Kubernetes、可观测性和微服务。数据库与中间件按主题展开，运维与服务部署按项目展开。空白笔记列在所属板块的“待学”入口中。侧栏展开当前主题，搜索覆盖全部云原生笔记。

正文直接读取 `云原生/`，新增笔记或目录后随下次构建自动加入。完全相同的非空 Markdown 合并阅读入口，优先展示项目部署目录中的版本。原笔记互链会转到同一阅读入口，有差异的同名手册分别收录。PDF 和 PowerPoint 阅读版使用 PDF.js，图片与压缩包随站点打包。

页面复用编程语言阅读模板，提供全文搜索、目录速览与完整笔记、代码复制、本篇目录、深色模式、打印和上次阅读记录。各板块的空白笔记放在自己的“待学”入口，补充正文后自动加入该板块正常目录，不移动源文件。[总封面、板块封面与提示词](cloud-native/README.md) 保存在 docs，使用内置 imagegen 生成。

回归检查：`python -m unittest discover -s docs/pages -p 'test_*.py'`，包含自动更新、重复手册的锚点跳转、原目录配图及编程语言阅读页的已有行为。

## 学习计划阅读页

学习计划按“进行中、阶段性完成、已结束或舍弃”分类。“进行中”先列主线，再列副线。MyBatis 学习计划和 AI 辅助学习指南归入“已结束或舍弃”。正文直接从 `学习计划/` 读取，支持 Markdown、无扩展名的 Markdown 文本和 HTML 指南。新增或修改文件后随构建更新，根目录指南归入“学习方法”。[学习计划阅读页](https://scpcddk.github.io/Learning-Notes/learning-plans/)

只使用一张总封面，内部分类和具体计划均为文字目录。封面通过内置 imagegen 生成，按用户要求使用钢笔；[封面、提示词与页面说明](learning-plans/README.md) 均保存在 docs。

Markdown 任务列表按原文渲染为只读复选框，并显示原文勾选数量；代码示例不计入任务统计，网页不自动更改学习进度。阶段状态沿用原目录，不根据日期或勾选比例推断完成。两份 HTML 保留原排版，可内嵌阅读或独立打开，其正文也参与全文搜索。

## AI 阅读页

正文直接读取 `AI/` 下的 Markdown 和 Python 实践代码，测试脚本不收录。原笔记与源码的互链转换为站内入口，新增或修改内容随构建更新。

共用编程语言阅读模板，支持全文搜索、目录速览、代码高亮与复制、本篇目录、相邻篇目、深色模式、打印和移动端阅读。公式由本地 MathJax 排版，Mermaid 流程图由本地组件绘制并提供可展开的源码；代码中的 `$`、反斜线和 HTML 字符按原文保留。Python 源码可直接阅读，但网页不执行代码。

首页与阅读页共用新版 AI 芯片、脑形神经网络封面，内部分类使用文字卡片。[封面与提示词](ai/README.md) 保存在 docs。自动收录、源码保真、公式与互链检查包含在 `python -m unittest discover -s docs/pages -p 'test_*.py'` 中。

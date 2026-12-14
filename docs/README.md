<p align="center">
  <img src="assets/readme-banner.webp" alt="Learning Notes：从一本笔记生长出的知识树" width="100%">
</p>

<p align="center">
  <a href="https://scpcddk.github.io/Learning-Notes/"><img src="assets/read-online.svg" alt="进入学习笔记 · 在线阅读 →" width="280" height="58"></a>
</p>

<p align="center">
  在浏览器中阅读笔记、搜索知识点、查看公式与课件<br>
  <a href="https://scpcddk.github.io/Learning-Notes/cloud-native/">云原生</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/ai/">AI</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/programming-languages/">编程语言</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/software-engineering/">软件工程与计算机基础</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/linux/">Linux</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/math/">数学</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/algorithms/">算法</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/front-end/">前端基础</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/learning-plans/">学习计划</a> ·
  <a href="https://scpcddk.github.io/Learning-Notes/general-studies/">通识与拓展</a>
</p>

学习常常从一个小小的疑问开始：一条公式为什么成立，一段代码为什么报错，一个熟悉的问题，为什么换个条件就有了不同的答案。这里记录着这些追问，也收拢着寻找答案时留下的草稿、练习和实践。

有课堂上尚未想透的概念，有做题时反复混淆的细节，也有项目跑通后的欣喜与排查故障时的曲折。从数学与算法的推演，到编程、后端、AI 与云原生的实践，我试着把零散的理解串联起来，让每一次“原来如此”，都能在日后的翻阅中找到来处。

笔记会继续生长，也会不断修订。愿这里既能留住学过的知识，也能留住思考的过程：走过的弯路成为后来可循的线索，今天写下的一点理解，成为明天向前的一步。

## 在线阅读

https://github.com/user-attachments/assets/440dfdf2-19f5-4a4a-9ecc-cf5bd5a349d5


在网站按 `Ctrl+K` 或 `Cmd+K` 搜索笔记，使用方向键选择结果，按 `Enter` 打开。阅读页支持代码复制和深浅色切换，长文可通过本篇目录跳到对应章节。

- **知识板块**按学科组织章节笔记、课件、源码与练习。[查看学科目录](https://scpcddk.github.io/Learning-Notes/#subjects)
- **工程实战**可按换热站项目、后端与数据库、AI 工程、基础设施筛选。首页精选依次展示 ReviewPlanner 的 AI 判分、人工改判与复习排期、学生选课系统面试复盘、换热站 Nginx 502 排查，以及换热站平台从校园网迁移到阿里云。[查看首页精选](https://scpcddk.github.io/Learning-Notes/#cases) · [浏览全部实战](https://scpcddk.github.io/Learning-Notes/practice/) · [阅读 ReviewPlanner 复盘](https://scpcddk.github.io/Learning-Notes/ai/#note-05ca9ac9dfc8)
- **交互式实验室**分为计算机组成原理、AI 工程实战、数据库工程实战和云原生运维实战。通过预设、逐步播放或分支选择观察状态变化。[查看实验目录](https://scpcddk.github.io/Learning-Notes/labs/) · [CPU 设计](https://scpcddk.github.io/Learning-Notes/labs/07_cpu_design.html) · [流式 LLM 回滚与重试](https://scpcddk.github.io/Learning-Notes/labs/llm_stream_recovery.html) · [MySQL 事务并发](https://scpcddk.github.io/Learning-Notes/labs/mysql_mvcc_concurrency.html) · [Nginx 502 排查](https://scpcddk.github.io/Learning-Notes/labs/nginx_502_troubleshooting.html) · [ReviewPlanner 复习结算与备份验证](https://scpcddk.github.io/Learning-Notes/labs/review_planner_simulation.html)

## 目录结构

目录树从仓库根目录开始，列出学习目录、笔记、练习、源码及主要网站文件，文件夹以 `/` 结尾。「空」表示本地文件夹内没有文件或子目录，Git 不单独收录这类目录。「计划补充」表示笔记文件已存在，正文尚为空。课件、图片和第三方组件只列代表项；Git 元数据、临时截图、构建产物和阅读预览缓存不展开。

<details>
<summary>展开仓库目录树</summary>

```text
./
├── .gitignore                                                # 本地网站、验证输出与 Python 缓存的忽略规则
├── .github/workflows/
│   └── pages.yml                                              # 学习笔记阅读网站的自动构建与发布
├── index.html                                                 # 仓库内可直接打开的实验目录
├── simulators/                                                # 可独立打开的工程实战模拟器
│   ├── llm_stream_recovery.html
│   ├── mysql_mvcc_concurrency.html
│   ├── nginx_502_troubleshooting.html
│   └── review_planner_simulation.html
├── docs/                                                       # 仓库介绍、配图与阅读网站
│   ├── .gitignore
│   ├── README.md
│   ├── 课件压缩记录-2026-11-01.md                              # 课件处理清单与验证记录
│   ├── 存储整理记录-2026-11-02.md
│   ├── 存储整理记录-2026-11-12.md                              # 本地构建产物、预览缓存与资源整理记录
│   ├── assets/
│   │   ├── readme-banner.webp                                   # README 横幅
│   │   ├── readme-banner.prompt.txt                            # 横幅生成提示词
│   │   └── read-online.svg                                    # 在线阅读入口
│   └── pages/                                                # 阅读页面与统一构建配置
│       ├── .gitignore
│       ├── README.md
│       ├── build_site.py                                     # 统一生成、打包与本地预览
│       ├── site_navigation.py                                # 首页、速查索引与跨板块导航
│       ├── card_art.py                                       # 首页卡片的工程图与实验图
│       ├── practice_archive.py                               # 工程实战归档
│       ├── interactive_labs.py                               # 交互实验目录与发布
│       ├── interactive-labs.md                               # 实验接入约定
│       ├── check_markdown_tables.py                          # Markdown 表格列数检查
│       ├── check_site_links.py                               # 站点路由、锚点与搜索索引检查
│       ├── test_ai.py
│       ├── test_cloud_native.py
│       ├── test_cover_performance.py
│       ├── test_frontend.py
│       ├── test_learning_plans.py
│       ├── test_markdown_tables.py
│       ├── test_programming.py
│       ├── test_reader_math.py
│       ├── test_software_engineering.py
│       ├── index.html                                        # 一级板块与科目目录共用模板
│       ├── favicon.png
│       ├── favicon.svg
│       ├── favicon.prompt.txt                                # 网站图标生成提示词
│       ├── shared/                                           # 共用样式、阅读交互与归档配置
│       │   ├── design-system.css
│       │   ├── navigation.css
│       │   ├── reader-tools.css
│       │   ├── reader-tools.js
│       │   ├── theme.js
│       │   ├── featured.json                                 # 首页精选案例
│       │   ├── practice-archive.json                         # 实战归档分类与收录范围
│       │   ├── practice-filter.js                            # 归档分类筛选
│       │   ├── catalog-corner.webp                           # 目录页角落装饰
│       │   └── catalog-corner.prompt.txt
│       ├── math/                                             # 数学板块总封面与提示词
│       ├── software-engineering/                            # 软件工程与计算机基础总封面、提示词及说明
│       ├── computer-organization/                            # 计组科目目录封面与提示词
│       ├── computer-networking/                              # 计算机网络科目封面与提示词
│       ├── software-testing/                                 # 软件测试科目封面与提示词
│       ├── software-requirements/                            # 软件需求与分析科目封面与提示词
│       ├── general-studies/                                  # 通识总封面、英语等四个专题封面与提示词
│       ├── probability-statistics/                           # 数学目录中的概率统计封面与提示词
│       ├── numerical-analysis/                               # 数学目录中的数值分析封面与提示词
│       ├── calculus/                                         # 高等数学
│       │   ├── 阅读页模板.html
│       │   ├── 速查提要.md                                   # 十章精要
│       │   ├── 速查笔记.html                                 # 离线阅读入口
│       │   └── 阅读资源/                                     # 封面与本地公式组件
│       │       ├── README.md
│       │       ├── tex-svg.js
│       │       ├── LICENSE
│       │       ├── input/tex/extensions/                     # MathJax 扩展脚本
│       │       └── 插图/                                     # 高斯公式示意图
│       ├── linear-algebra/                                   # 线性代数
│       │   ├── 阅读页模板.html
│       │   ├── 速查笔记.html                                 # 离线阅读入口
│       │   └── 阅读资源/                                     # 封面与本地公式组件
│       │       ├── README.md
│       │       ├── tex-svg.js
│       │       ├── LICENSE
│       │       └── input/tex/extensions/                     # MathJax 扩展脚本
│       ├── discrete-math/                                    # 离散数学阅读模板、封面与提示词
│       ├── algorithms/                                       # 算法阅读模板、封面与提示词
│       ├── linux/                                            # Linux 阅读模板、Tux 封面与提示词
│       │   ├── index.html
│       │   └── 精要速查.md
│       ├── programming/                                      # 编程语言及其他板块共用的阅读模板
│       │   ├── 阅读页模板.html
│       │   └── 阅读资源/                                     # 编程语言、C/C++、Java、Python 四张封面与提示词
│       │       └── README.md
│       ├── cloud-native/                                     # 云原生说明、总封面、模块与中间件封面及提示词
│       ├── learning-plans/                                   # 学习计划阅读页说明、唯一总封面与提示词
│       ├── front-end/                                        # 前端说明、总封面、三个板块封面与提示词
│       ├── ai/                                               # AI 阅读页、芯片封面与提示词
│       └── vendor/                                           # PDF.js 阅读器、Mermaid 图表脚本及许可证
├── 编程语言/
│   ├── C与C++/
│   │   ├── C语言头文件.md
│   │   ├── STL.md
│   │   ├── 位运算.md
│   │   ├── 宏定义.md
│   │   ├── 查找函数.md
│   │   └── 杂项.md
│   ├── JAVA/
│   │   ├── Java基础语法/
│   │   │   ├── 核心语法/                                       # 面向对象、集合框架、知识点图解
│   │   │   │   ├── 面向对象程序设计.md
│   │   │   │   ├── Java集合框架.md
│   │   │   │   └── 知识点图解.html
│   │   │   ├── 补充理解/                                       # JDK 新特性、杂项与补充笔记
│   │   │   │   ├── JDK新特性.md                                # 计划补充
│   │   │   │   ├── 杂项.md
│   │   │   │   └── 补充理解.md
│   │   │   ├── 习题/
│   │   │   │   ├── 面向对象程序设计习题1.md
│   │   │   │   └── 面向对象程序设计掌握情况自测题1.md
│   │   │   └── 期末复习/
│   │   │       ├── 期末复习资料.md
│   │   │       ├── 期末知识点速过.md
│   │   │       ├── 类图绘画方法.md
│   │   │       ├── 大礼包题目补充理解/
│   │   │       │   ├── 期末补充理解1.md
│   │   │       │   ├── 期末补充理解2.md
│   │   │       │   ├── 期末补充理解3.md
│   │   │       │   └── 类变量VS实例变量.md
│   │   │       ├── 题目/
│   │   │       │   ├── 期末复习习题1.md
│   │   │       │   └── 期末复习习题2.md
│   │   │       ├── 上课课件/
│   │   │       └── java大礼包.zip
│   │   ├── MyBatis/
│   │   │   ├── 知识笔记/
│   │   │   │   ├── MyBatis基础篇/
│   │   │   │   │   ├── MyBatis基础篇.md
│   │   │   │   │   ├── MyBatis-Plus.md
│   │   │   │   │   ├── 基础篇辅助理解.md
│   │   │   │   │   └── 补充理解/                               # 事务、设计与性能问题
│   │   │   │   │       ├── 事务补充理解.md
│   │   │   │   │       ├── 常见设计问题.md
│   │   │   │   │       └── 常见性能问题与排查思路.md
│   │   │   │   ├── MyBatis进阶篇.md
│   │   │   │   └── MyBatis深度篇.md
│   │   │   └── MyBatis实践记录/
│   │   │       ├── MyBatis 实践记录.md
│   │   │       ├── MyBatis-Plus 实践记录.md
│   │   │       └── MyBatis错题与易错点.md
│   │   ├── Spring/
│   │   │   ├── Spring Core/                                    # IOC、AOP 与知识图谱
│   │   │   │   ├── Spring Core(IOC+AOP).md
│   │   │   │   └── 知识图谱.html
│   │   │   ├── Spring MVC/
│   │   │   │   ├── Markdown/                                   # JavaWeb、Spring MVC 笔记
│   │   │   │   │   ├── JavaWeb.md
│   │   │   │   │   └── Spring MVC.md
│   │   │   │   ├── MVC知识图谱.html
│   │   │   │   └── Image/
│   │   │   ├── Spring Boot/
│   │   │   │   └── Spring Boot.md
│   │   │   ├── Spring Cloud.md                                 # 计划补充
│   │   │   ├── Spring Data.md                                  # 计划补充
│   │   │   └── Java Web → Spring MVC → Spring Boot 完整辨析.md
│   │   └── 实战日志/                                           # 项目接手、测试与查漏
│   │       ├── 陌生项目接手.md
│   │       ├── 心跳与事件接口测试复盘.md
│   │       └── Java项目问题定位与排查指南.md
│   └── Python/
│       ├── Python基础语法/
│       │   ├── 核心语法.md
│       │   └── 补充理解/
│       │       ├── 数据容器补充理解.md
│       │       └── 杂项.md
│       ├── Python后端/
│       │   ├── Python后端开发笔记.md
│       │   └── 常用API+命令速查表.md
│       ├── 环境与依赖管理/
│       │   ├── Conda.md
│       │   ├── uv.md
│       │   └── venv+pip.md
│       ├── 习题/
│       │   ├── 基础语法习题1.md
│       │   ├── 基础语法习题2.md
│       │   └── 数据容器习题1.md
│       └── 课件/                                               # 语法、数据分析与建模资料
├── 算法/
│   ├── README.md                                              # 课程、专题、题单与在线阅读导航
│   ├── 数据结构与算法（C语言版）/
│   │   ├── 课件/                                               # 九章 PDF 课件与补充材料
│   │   ├── 补充代码/                                           # 课件对应的 C 语言示例与用例
│   │   │   ├── polynomial-add.c                               # 一元多项式相加
│   │   │   ├── postfix-eval.c                                 # 后缀表达式求值
│   │   │   ├── cross-list-insert.c                            # 十字链表插入
│   │   │   ├── huffman-build.c                                # 哈夫曼树构造
│   │   │   ├── dijkstra-matrix.c                              # Dijkstra 最短路
│   │   │   ├── floyd.c                                        # Floyd 最短路
│   │   │   ├── kruskal.c                                      # Kruskal 最小生成树
│   │   │   ├── avl-rebalance.c                                # AVL 树调整
│   │   │   ├── radix-sort.c                                   # 基数排序
│   │   │   └── 用例.json
│   │   └── 习题/                                               # 空
│   └── 算法竞赛（C与C++）/
│       ├── 数据结构/                                           # 单调栈、例题与基础资料
│       │   ├── 单调栈.md
│       │   └── 例题.md
│       ├── 排序/                                               # 冒泡、插入、选择排序
│       │   ├── 冒泡排序.md
│       │   ├── 插入排序.md
│       │   └── 选择排序.md
│       ├── 搜索与树/
│       │   ├── DFS,BFS/
│       │   │   ├── dfs,bfs使用场景.md
│       │   │   └── 例题                                        # 无扩展名的题单
│       │   ├── 二分搜索/
│       │   │   └── 例题
│       │   └── 树/                                             # 平衡二叉搜索树、树论资料
│       │       └── 平衡二叉搜索树.md
│       ├── 图论/
│       │   ├── Floyd/                                          # 算法笔记与 C++ 实现
│       │   │   ├── Floyd.md
│       │   │   └── Floyd.cpp
│       │   └── 例题
│       ├── 动态规划/
│       │   ├── 分析组合数与排列数.md
│       │   └── 例题
│       ├── 贪心算法/
│       │   ├── Johnson rule.md
│       │   └── 例题
│       ├── 高精度/
│       │   ├── 高精度.md
│       │   └── 例题
│       ├── 数学/
│       │   ├── 素数.md
│       │   ├── 牛顿迭代法.md
│       │   ├── 例题
│       │   ├── 位运算/
│       │   │   └── 颠倒位 & 统计“1”的个数.md
│       │   └── 欧拉函数/                                       # 欧拉函数、偶数性证明、积性函数
│       │       ├── 欧拉函数.md                                 # 计划补充
│       │       ├── 欧拉函数偶数性证明.md                       # 计划补充
│       │       └── 积性函数.md                                 # 计划补充
│       ├── 杂项/
│       │   ├── GCD LCM.md
│       │   ├── 逆波兰表示法.md
│       │   ├── 约瑟夫环问题.md
│       │   ├── 枚举/
│       │   │   ├── 不降原则.md
│       │   │   └── 例题
│       │   └── KMP/                                            # C 语言实现
│       │       └── KMP.c
│       └── 大一寒假集训/                                       # 集训讲义与题解
├── 软件工程与计算机基础/
│   ├── 计算机组成原理/
│   │   ├── 笔记/
│   │   │   ├── 章节笔记/
│   │   │   │   ├── 阅读指南.md
│   │   │   │   ├── 第一章 数字逻辑基础/
│   │   │   │   │   ├── 01_digital_logic.html
│   │   │   │   │   └── 第一章.md
│   │   │   │   ├── 第二章 组合逻辑设计/
│   │   │   │   │   ├── 02_combinational_logic.html
│   │   │   │   │   └── 第二章.md
│   │   │   │   ├── 第三章 时序逻辑设计/
│   │   │   │   │   ├── 03_sequential_logic.html
│   │   │   │   │   └── 第三章.md
│   │   │   │   ├── 第四章 算术电路/
│   │   │   │   │   └── 第四章.md                               # 计划补充
│   │   │   │   ├── 第五章 常见数字模块/
│   │   │   │   │   ├── 05_digital_building_blocks.html
│   │   │   │   │   └── 第五章.md
│   │   │   │   ├── 第六章 体系结构/
│   │   │   │   │   ├── 06_mips_architecture.html
│   │   │   │   │   ├── 第六章.md                               # MIPS 指令、编译、函数调用与寻址
│   │   │   │   │   └── 阅读资源/                               # 学习主线、编译运行与函数调用示意图
│   │   │   │   ├── 第七章 CPU设计/
│   │   │   │   │   ├── 07_cpu_design.html
│   │   │   │   │   ├── 第七章.md                               # 单周期、多周期与流水线处理器
│   │   │   │   │   └── 阅读资源/                               # 数据通路、控制器与流水线示意图
│   │   │   │   └── 第八章 存储设计/
│   │   │   │       ├── 08_memory_system.html
│   │   │   │       └── 第八章.md                               # Cache、虚拟内存与存储器映射 I/O
│   │   │   ├── 计算机组成原理思维导图.pdf
│   │   │   └── 计组笔记加题库.docx
│   │   ├── 课件资源/
│   │   └── 习题/
│   ├── 计算机网络/
│   │   └── README.md                                          # 科目入口，正文笔记待补充
│   ├── 软件测试/
│   │   ├── 知识笔记/
│   │   │   └── 软件测试体系.md
│   │   └── 软件测试实践记录/
│   │       ├── Java与Spring Boot测试实践.md
│   │       └── 软件测试错题与易错点.md
│   └── 软件需求与分析/
│       ├── 课件/
│       └── 软需/                                              # 章节笔记与需求分析、设计资料
│           ├── 软需笔记/                                      # 第 1 至 9 章 PDF 笔记
│           └── 软件需求分析与设计/                            # 9 章讲义、易错题与测验样题
├── 数学/
│   ├── README.md                                              # 数学总导航与科目入口
│   ├── 高等数学/
│   │   ├── README.md                                          # 十章主线、专题与阅读页面导航
│   │   ├── 高等数学基础概念/                                   # 第一至十章：极限、微积分、级数等
│   │   │   ├── 第一章 极限与连续.md
│   │   │   ├── 第二章 导数与微分.md
│   │   │   ├── 第三章 微分中值定理与导数的应用.md
│   │   │   ├── 第四章 积分及其应用.md
│   │   │   ├── 第五章 无穷级数.md
│   │   │   ├── 第六章 向量代数与空间解析几何.md
│   │   │   ├── 第七章 多元函数的微分法及其应用.md
│   │   │   ├── 第八章 重积分.md
│   │   │   ├── 第九章 曲线积分与曲面积分.md
│   │   │   └── 第十章 微分方程.md
│   │   ├── 补充理解/                                           # 16 篇：方法选择、反例、换元与几何应用
│   │   │   ├── 极限计算方法选择与泰勒阶数.md
│   │   │   ├── 反常积分的拆分与收敛判断.md
│   │   │   ├── 多元极限与可微反例.md
│   │   │   ├── 格林高斯斯托克斯公式的选择.md
│   │   │   ├── 幂级数特殊题型.md
│   │   │   ├── 定理条件与反例速查.md
│   │   │   ├── 二重积分换元法.md
│   │   │   ├── 区域最值问题.md
│   │   │   ├── 华莱士公式.md
│   │   │   ├── 可微性证明.md
│   │   │   ├── 奇偶性.md
│   │   │   ├── 形心公式.md
│   │   │   ├── 微分方程判断过程.md
│   │   │   ├── 积分微元辨析.md
│   │   │   ├── 罗尔定理的使用.md
│   │   │   └── 高斯公式/
│   │   │       └── 高斯公式.md                                # 同目录另有配图
│   │   └── 题目/                                               # 历年试卷与 30 道分章自测
│   │       └── 章节自测与解析.md
│   ├── 线性代数/
│   │   ├── README.md                                          # 科目导航与阅读页面入口
│   │   ├── 基础概念/
│   │   │   ├── 笔记/                                           # 七章笔记、阅读指南与拓展阅读
│   │   │   │   ├── 阅读指南.md
│   │   │   │   ├── 第一章 行列式.md
│   │   │   │   ├── 第二章 矩阵.md
│   │   │   │   ├── 第三章 向量组的线性相关性.md
│   │   │   │   ├── 第四章 线性方程组.md
│   │   │   │   ├── 第五章 矩阵相似对角化.md
│   │   │   │   ├── 第六章 二次型.md
│   │   │   │   ├── 第七章 线性空间与线性变换.md
│   │   │   │   └── 拓展阅读 Cayley–Hamilton、最小二乘与SVD.md
│   │   │   └── 课件/
│   │   │       └── 第七章 线性空间与线性变换/                  # 3 份 PPTX，涵盖空间、变换与欧几里得空间
│   │   └── 习题/
│   │       ├── 第一章 行列式 习题.md
│   │       ├── 第二章 矩阵 习题.md
│   │       ├── 第三章 向量组 习题.md
│   │       ├── 第四章 线性方程组 习题.md
│   │       ├── 第五章 相似对角化 习题.md
│   │       ├── 第六章 二次型 习题.md
│   │       └── 第七章 线性空间与线性变换 习题.md
│   ├── 离散数学/
│   │   ├── README.md                                          # 课件、笔记、习题与在线阅读入口
│   │   ├── 离散数学概念/
│   │   │   ├── 速查笔记.md
│   │   │   ├── 总复习.pdf
│   │   │   └── 章节课件/
│   │   │       └── 1数理逻辑/                                  # 9 份 PDF，涵盖命题逻辑、范式与推理
│   │   ├── 补充理解/                                           # Warshall 算法、命题符号化等
│   │   │   ├── Warshall算法.md
│   │   │   ├── 命题符号化.md
│   │   │   └── 杂项.md
│   │   └── 习题/                                               # 数理逻辑、集合与关系、图论等
│   │       ├── 数理逻辑习题1.md
│   │       ├── 集合与关系习题1.md
│   │       ├── 离散数学习题1.md
│   │       ├── 离散数学习题2.md
│   │       └── 图论.md
│   ├── 概率论与数理统计/
│   │   ├── 基础概念/
│   │   │   ├── 概率论/                                         # 随机事件、随机变量、分布与数字特征
│   │   │   │   ├── 第一章 随机事件与概率.md
│   │   │   │   ├── 第二章 随机变量及其分布.md
│   │   │   │   ├── 第三章 二维随机变量及其分布.md
│   │   │   │   ├── 第四章 随机变量的数字特征.md
│   │   │   │   └── 第五章 大数定理与中心极限定理.md            # 计划补充
│   │   │   └── 数理统计/                                       # 抽样、参数估计与假设检验的章节占位文件
│   │   │       ├── 第六章 样本与抽样分布.md                    # 计划补充
│   │   │       ├── 第七章 参数估计.md                          # 计划补充
│   │   │       └── 第八章 假设检验.md                          # 计划补充
│   │   └── 习题/                                               # 八章练习、参考答案与修订记录
│   │       ├── 第一章 随机事件与概率 习题.md
│   │       ├── 第二章 随机变量及其分布 习题.md
│   │       ├── 第三章 二维随机变量及其分布 习题.md
│   │       ├── 第四章 随机变量的数字特征 习题.md
│   │       ├── 第五章 大数定理与中心极限定理 习题.md
│   │       ├── 第六章 样本与抽样分布 习题.md
│   │       ├── 第七章 参数估计 习题.md
│   │       ├── 第八章 假设检验 习题.md
│   │       └── 题意与答案修订记录.md
│   └── 数值分析/                                               # 空
├── 前端基础/
│   ├── 标记语言/
│   │   ├── HTML.md                                             # 计划补充
│   │   ├── CSS.md                                              # 计划补充
│   │   ├── Markdown.md
│   │   └── LaTeX.md
│   ├── JavaScript/
│   │   ├── JavaScript.md
│   │   └── JSON.md
│   └── Vue/
│       ├── Vue.md
│       └── npm.md
├── Linux/
│   ├── Shell.md
│   ├── 核心知识/
│   │   ├── Linux命令大全.md
│   │   └── 知识图谱.html
│   ├── 补充理解/                                               # WSL、curl 图解及其他补充
│   │   ├── WSL 终端文件下载与安装使用笔记.md
│   │   ├── curl命令图解.md
│   │   ├── Linux优越性.md
│   │   └── 补充理解.md
│   └── 习题/
│       ├── 命令习题1.md
│       └── 命令习题2.md
├── 云原生/
│   ├── 云计算基础/
│   │   └── 云计算技术与架构.zip                               # 云计算课程资料包
│   ├── Docker/
│   │   ├── Docker.md
│   │   ├── 镜像仓库与版本管理.md
│   │   └── Docker图解.html                                     # 同目录另有配图
│   ├── 数据库与中间件/
│   │   ├── MySQL/
│   │   │   ├── 基础知识/
│   │   │   │   ├── MySQL.md
│   │   │   │   ├── SQLCheatSheet-ByGeekHour.pdf
│   │   │   │   ├── 系统操作手册/                               # Windows、Linux、WSL2-Ubuntu
│   │   │   │   │   ├── Windows系统操作手册.md
│   │   │   │   │   ├── Linux系统操作手册.md
│   │   │   │   │   └── WSL2-Ubuntu MySQL操作手册.md
│   │   │   │   └── 小窍门/
│   │   │   │       └── 外键.md
│   │   │   ├── 练习/
│   │   │   │   ├── 基础练习1.md
│   │   │   │   └── 进阶练习1.md
│   │   │   └── 操作踩坑手册/
│   │   │       ├── MySQL 实践记录.md
│   │   │       └── MySQL错题与易错点.md
│   │   ├── EMQX/                                               # MQTT、部署与验证记录
│   │   │   ├── EMQX.md
│   │   │   └── EMQX 物联网中间件部署与验证实录.md               # 同目录另有协议文档与讲义
│   │   ├── MinIO/
│   │   │   ├── MinIO.md
│   │   │   ├── EMQX+MinIO部署手册.md
│   │   │   └── MinIO-Java/                                     # Java 接入笔记及配图
│   │   │       ├── md/
│   │   │       │   └── minio.md
│   │   │       └── image/                                      # 笔记配图
│   │   ├── Nginx/                                              # 基础笔记、部署运维与配图
│   │   │   ├── Nginx.md
│   │   │   ├── Nginx 部署运维手册.md
│   │   │   └── Image/                                          # 操作截图
│   │   ├── SRS/                                                # 流媒体服务与部署
│   │   │   ├── SRS流媒体服务器操作手册.md
│   │   │   └── SRS流媒体部署.md
│   │   ├── Redis.md                                            # 数据结构、旁路缓存与排障
│   │   ├── Kafka.md                                            # 分区日志、消费进度与可靠性
│   │   ├── RocketMQ.md                                         # 消息类型、重试与幂等
│   │   ├── Nacos.md                                            # 服务发现与配置管理
│   │   └── Prometheus+Grafana.md                               # 指标采集、面板与告警
│   ├── DevOps/
│   │   ├── Git.md
│   │   ├── Maven.md
│   │   └── CI-CD.md
│   ├── 可观测性/
│   │   ├── OpenTelemetry.md                                    # Trace、上下文传播与 Collector
│   │   └── Loki.md                                             # 日志采集、标签与 LogQL
│   ├── 运维与服务部署/
│   │   ├── 换热站项目/                                         # 打包、部署、迁移、备份与故障排查
│   │   │   ├── README.md                                      # 项目简介和界面截图
│   │   │   ├── 项目运行截图/
│   │   │   └── 部署与运维手册/
│   │   │       ├── 项目流程.md
│   │   │       ├── Docker打包.md
│   │   │       ├── Spring Boot 后端 API 部署.md
│   │   │       ├── Nginx 部署运维手册.md
│   │   │       ├── EMQX+MinIO部署手册.md
│   │   │       ├── EMQX 物联网中间件部署与验证实录.md
│   │   │       ├── SRS流媒体部署.md
│   │   │       ├── 云平台部署与运维踩坑手册.md
│   │   │       ├── 校园网到阿里云迁移手册.md
│   │   │       ├── 打包备份操作手册.md
│   │   │       └── 站点乱码问题排查与修复全记录.md
│   │   └── 学生选课系统/
│   │       ├── 学生选课系统面试复盘.md                         # 授权审计、并发停招与 Spring Boot 启动回归
│   │       └── 项目总计划书.md                                 # 学生选课与成绩管理系统需求基线与阶段任务
│   ├── AIOps/                                                  # 空
│   ├── Kubernetes/
│   │   ├── K8s编排.md                                          # 工作负载、服务、探针与发布
│   │   └── Helm.md                                             # Chart、模板渲染与回滚
│   └── 微服务.md                                               # 服务边界、可靠调用与事务 Outbox
├── AI/
│   ├── Agent/                                                 # Agent 原理、工具操作、方法指导与实践
│   │   ├── Agent原理与开发.md                                 # Agent Loop、工具调用、上下文与停止条件
│   │   ├── Agent工具使用手册.md                               # Codex CLI、Pi、DSH 等工具的安装、使用与排错
│   │   ├── Agent方法指南/                                      # 任务探索、排障、审查与方案决策方法
│   │   │   └── 会话分支工作流.md                               # 多分支探索、假设验证、反向审查与组合实验
│   │   └── Agent实践案例/
│   │       ├── Agent工作流指南.md                             # 任务卡、执行验收与实践记录编写指导
│   │       └── Agent实践记录.md                               # Codex / Pi / DSH 实际操作、问题排查、验证结果与经验
│   ├── 基础知识/
│   │   ├── AI 原理与应用开发笔记.md                            # 原理、关键代码片段与完整源码入口
│   │   └── 补充理解/                                           # 错误处理与异常处理
│   │       ├── 错误处理.md
│   │       └── 异常处理.md
│   ├── AI实践记录/
│   │   ├── ReviewPlanner 复习结算与人工改判.md                   # 业务复盘与交互演示
│   │   ├── 聊天客户端.py
│   │   ├── 流式聊天.py
│   │   ├── 流式工具解析.py
│   │   ├── 工具调用助手.py
│   │   ├── 会话存储.py
│   │   ├── 知识库问答.py
│   │   ├── 检索评估.py
│   │   ├── 错误处理.py
│   │   ├── 因果Transformer块.py                                # 因果注意力与残差连接
│   │   ├── 微型语言模型.py                                    # 字符级模型训练与生成
│   │   ├── 本地模型推理.py                                    # 加载预训练模型并解码新增 Token
│   │   ├── LoRA微调练习.py                                    # 训练、保存并重新加载适配器
│   │   ├── test_应用示例.py
│   │   └── test_错误处理.py                                    # 配套测试
│   ├── 提示词模板/
│   │   ├── 个人笔记风格提示词.md
│   │   ├── 通用笔记补充提示词.md                                # 适用于不同项目的资料筛选、增量整理和归档规则
│   │   ├── 知识点练习.md
│   │   └── 学习计划/                                           # 学习计划书生成提示词
│   │       ├── 学习计划书生成提示词.md
│   │       └── 学习计划书生成提示词简化版.md
│   └── AI错题与易错点.md
├── 学习计划/
│   ├── 进行中/
│   │   ├── 主线/                                               # Java 后端、项目与两年成长路线
│   │   │   ├── 后端 × AI 应用 × 云原生：两年成长路线.md
│   │   │   └── Java后端工程能力提升计划-2026-10.md
│   │   └── 副线/
│   │       ├── AI学习计划书.md
│   │       ├── Docker学习计划.md
│   │       ├── Git 知识点学习与实践计划书.md
│   │       └── 金融知识学习总览.md
│   ├── 未开始/
│   │   ├── Python 学习与能力补齐计划.md
│   │   ├── Redis 系统学习计划书.md
│   │   └── 软件测试体系学习计划书.md
│   ├── 阶段性完成/
│   │   ├── Java后端分阶段学习计划.md
│   │   └── MySQL.md
│   └── 已结束或舍弃/
│       ├── Agent 工具使用与架构学习计划.md
│       ├── MyBatis学习计划.md
│       ├── Python 学习计划书.md
│       ├── Python 后端长期学习计划.md
│       ├── Java 云原生 AI & AIOps 12周进阶计划.md
│       ├── AI辅助学习指南_软件工程大一.html
│       ├── 云原生与AIOps四阶段演进路线.html
│       └── 数学建模编程手一月计划.md
└── 通识与拓展/
    ├── 金融/
    │   ├── 我的金融笔记.md
    │   └── 投资决策复盘.md
    ├── 思维/
    │   └── 问题解决思维.md
    ├── 英语/
    │   ├── README.md                                          # 英语学习导航
    │   ├── 词汇与搭配.md
    │   ├── 语法与长难句.md
    │   ├── 阅读与写作.md
    │   ├── 听力与口语.md
    │   └── 技术英语.md
    ├── 趣味/                                                   # 空
    └── 法律/
        ├── 01 民法典合同编.md
        ├── 02 劳动合同法.md
        ├── 03 公司法.md
        ├── 04 著作权法与开源许可证.md
        ├── 05 个人信息保护法.md
        └── 06 AI 服务相关法律规定.md
```

</details>

## 查阅说明

从顶部在线入口选择学习板块，再按需要查阅：

| 学习目的 | 内容入口 |
| --- | --- |
| 梳理知识 | 基础概念、核心语法、核心知识与补充理解 |
| 练习复习 | 习题、题目、期末复习与错题记录 |
| 回顾实践 | Java 实战日志、AI 实践记录、云原生部署手册与工程实战归档 |

**AI 实践**中，代码达到 100 行的完整练习单独存放，注释和空行计入行数。原理笔记在对应章节保留关键片段和源码跳转，第 121.2 节列出运行入口和依赖。[AI 原理与应用开发笔记](../AI/基础知识/AI%20原理与应用开发笔记.md) · [AI 实践记录](../AI/AI实践记录/)

**本地与离线阅读**：下载完整仓库，按 [阅读网站说明](pages/README.md) 生成站点并启动本机预览，即可在本地浏览已接入阅读页的各个板块。笔记正文、配图、公式组件和打包的课件随站点保存；指向 GitHub 的原文件及外部资源仍需联网。

首次使用先按上述说明安装依赖。之后在仓库根目录打开终端，运行以下命令即可生成或重新生成本地网站并启动预览：

~~~powershell
python docs/pages/build_site.py --output docs/site --serve
~~~

在浏览器访问 [本地网站](http://127.0.0.1:8768/)，阅读期间保持终端运行，结束时按 `Ctrl+C` 停止预览。

只想运行交互实验时，可在完整仓库中用浏览器直接打开根目录的 [index.html](../index.html)。各模拟器也可从章节笔记目录单独打开。

`docs/site` 是自动生成的本地网站副本。清理该目录可以释放磁盘空间，原笔记、原课件和已发布的线上网站不受影响；需要本地阅读时，重新运行上面的命令即可恢复。

**原始文件阅读**：所有板块的原始笔记、源码和课件均可下载查阅。Markdown 使用支持 LaTeX 公式的阅读器，HTML 下载后用浏览器打开，PDF、Office 资料使用对应工具。GitHub 中的 HTML 文件页展示源码。

## 使用与引用

本仓库用于个人学习与复习。引用或转载个人笔记请注明出处；第三方课件、试卷等资料的使用要求以原作者规定为准。

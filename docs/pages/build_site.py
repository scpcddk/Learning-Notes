"""Package the mathematics, algorithms and Linux reading pages for GitHub Pages.

Generate and package every subject:
    python docs/pages/build_site.py --output <site-directory>

The output is a static site. Repository links point back to GitHub, while the
reading pages link to each other through stable, relative website routes.
"""
import argparse
import hashlib
import html
from html import escape
from html.parser import HTMLParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from inspect import cleandoc
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token
from PIL import Image

from interactive_labs import discover_labs
from site_navigation import build_navigation, quick_index_image, quick_index_panel, read_article_data


PAGE_ROOT = Path(__file__).resolve().parent
REPO = PAGE_ROOT.parents[1]
ENGINEERING_BOARD = "软件工程与计算机基础"
OPERATING_SYSTEMS_BOARD = "操作系统与命令行"
PRODUCT_BUSINESS_BOARD = "产品与商业思考"
# Keep published bookmarks and Markdown links working after these source moves.
READER_PATH_MOVES = {
    "java": {
        "MyBatis/MyBatis错题与易错点.md": "MyBatis/MyBatis实践记录/MyBatis错题与易错点.md",
        "Spring/Spring MVC/Markdown/JavaWeb.md": "Spring/Spring MVC/JavaWeb.md",
        "Spring/Spring MVC/Markdown/Spring MVC.md": "Spring/Spring MVC/Spring MVC.md",
    },
    "cloud-native": {
        "运维与服务部署/学生选课系统/面试复盘.md": "运维与服务部署/学生选课系统/技术决策与工程实践.md",
        **{f"运维与服务部署/换热站项目/{old_folder}{name}.md": f"运维与服务部署/换热站项目/部署与运维手册/{name}.md"
           for old_folder in ("", "记录手册/") for name in (
            "Docker打包", "EMQX 物联网中间件部署与验证实录", "EMQX+MinIO部署手册", "Nginx 部署运维手册",
            "SRS流媒体部署", "Spring Boot 后端 API 部署", "云平台部署与运维踩坑手册", "打包备份操作手册",
            "校园网到阿里云迁移手册", "站点乱码问题排查与修复全记录", "项目流程")},
    },
    "learning-plans": {
        "AI辅助学习指南_软件工程大一.html": "已结束或舍弃/AI辅助学习指南_软件工程大一.html",
        "进行中/MyBatis学习计划.md": "已结束或舍弃/MyBatis学习计划.md",
        **{f"进行中/{name}.md": f"进行中/主线/{name}.md" for name in (
            "AI学习计划书", "Java后端分阶段学习计划", "Java后端工程能力提升计划-2026-10",
            "后端 × AI 应用 × 云原生：两年成长路线", "后端小项目")},
        **{f"进行中/{name}.md": f"进行中/副线/{name}.md" for name in (
            "Docker学习计划", "Python 学习与能力补齐计划")},
    },
}
# Lossless repacking changes file digests. Keep the existing reading previews
# and published algorithm bookmarks for these files.
READING_DIGEST_ALIASES = {
    "ccaad733923fd90fe50f3d2ddb1d37ce4fad30060fa93e6a09b2ec9bc14568bf": "f451a496c9d940a6f6f53a07d20a05804fc2e2eaa8e70ae1af1ec1429458cc5a",
    "c6cc6a3517cce08d6866c5a181a4a31ba01d55f429e5d9df9cef00acbb91125a": "7c5a87695bfa433fcf13842b52f3fd31d6d7bee0ab9a78fae00d4c064fd6fbfb",
    "4a9d69e196e62fa571d2d281bd2b2f75b4847faca485676d28e3c438fd21f2ba": "a99de439afc66b4a4e977f4b6085091a56dde7465c639c3cfb1ce1d9a58ab167",
    "bd98a32b32478af04a611cef512c2b0662852ebb402a00b8999054ed79f86736": "c84da67326e35e2549d512d35e70ba2537b0276ff2bdb27db948e9b043249465",
    "7a3fcc13e995ea9030b6336719c56e5ad69791444098eae5973ad53540dc71cc": "f451a496c9d940a6f6f53a07d20a05804fc2e2eaa8e70ae1af1ec1429458cc5a",
    "8f35ef899f25d6d894d0f6c60716809faa6ead5d290138969b9b235ad0735b37": "7c5a87695bfa433fcf13842b52f3fd31d6d7bee0ab9a78fae00d4c064fd6fbfb",
    "35e1e902dd5915193857e81b5fb1ea1135809cf9214eb0d50b7e309711c54886": "a99de439afc66b4a4e977f4b6085091a56dde7465c639c3cfb1ce1d9a58ab167",
    "e1059321c909ad36b6d404e5ff43e9045096d1aa3a55573fd553f624f99f5217": "8e0a1fb02a0125cfce8e43ef7c773a5fe9d9b8e2153edc249eba3c687f129e61",
    "4484e530a0cc0c82cc44bfe677efb260b286176d7fd4724bb1ef2d122df61405": "05a4c0f9ccf7806bdf9c2d8c2f497506f86bcf3dc96ff549cfec345f3e4f993f",
}
SUBJECTS = (
    ("calculus", PAGE_ROOT / "calculus"),
    ("linear-algebra", PAGE_ROOT / "linear-algebra"),
)
DATA = re.compile(r'(<script type="application/json" id="chapter-data">)([\s\S]*?)(</script>)')
HREF = re.compile(r'(?P<prefix>\bhref\s*=\s*)(?P<q>["\'])(?P<url>[^"\']*)(?P=q)')
READER_CONFIG = re.compile(r'(<script type="application/json" id="language-data">)([\s\S]*?)(</script>)')
OFFLINE_CONTACT_ASSETS = (
    '<link rel="stylesheet" href="../shared/contact.css">\n'
    '<script defer src="../shared/contact.js"></script>\n'
)


def reading_digest(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return READING_DIGEST_ALIASES.get(digest, digest)


def read_template(path, *, catalog=False):
    """Inline shared UI assets, including in the portable mathematics readers."""
    text = path.read_text(encoding="utf-8")
    shared = PAGE_ROOT / "shared"
    theme = (shared / "theme.js").read_text(encoding="utf-8")
    styles = (shared / "design-system.css").read_text(encoding="utf-8")
    # Initialize before subject scripts; place visual rules after subject styles.
    text = text.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<script data-shared-theme>' + theme + '</script>', 1)
    text = text.replace('</head>', '<style data-design-system>\n' + styles + '</style>\n</head>', 1)
    kind = "catalog-page" if catalog else "reader-page"
    if path.name == "阅读页模板.html" and path.parent.name in ("calculus", "linear-algebra"):
        kind += " math-reader"
        text = text.replace("</head>", OFFLINE_CONTACT_ASSETS + "</head>", 1)
    return text.replace('<body>', '<body class="' + kind + '">', 1)


def reader_cover_fields(config):
    yield config, 'coverUrl'
    for section in config.get('sections', []):
        yield section, 'cover'
        for topic in section.get('topics', []):
            yield topic, 'cover'


def optimize_site_covers(output, *, pages=None):
    """Serve responsive WebP covers while keeping source PNGs and offline pages intact."""
    output = output.resolve()
    variants = {}
    sizes = '(max-width:600px) calc(100vw - 40px), (max-width:840px) 45vw, (max-width:1230px) 38vw, 540px'

    def cover(url, page):
        parts = urlsplit(html.unescape(url))
        if parts.scheme or parts.netloc or Path(parts.path).suffix.lower() not in ('.png', '.webp'):
            return None
        source = (page.parent / unquote(parts.path)).resolve()
        if not source.is_relative_to(output) or not source.is_file():
            return None
        image_sizes = None
        if source.name == "home-book-chip.webp":
            widths = (480, 800, 1200)
            image_sizes = "(max-width:900px) calc(100vw - 40px), min(46vw, 67vh, 690px)"
        elif source.name == "about-bird.webp":
            widths = (320, 640)
            image_sizes = "(max-width:520px) 184px, 290px"
        elif source.name in ("lab-index-art.webp", "quick-index-art.webp", "product-index-art.webp"):
            widths = (640, 960, 1280)
            image_sizes = "(max-width:900px) calc(100vw - 40px), min(60vw, 888px)"
        elif source.parent.name == "project-covers":
            widths = (480, 800, 1200)
            image_sizes = "(max-width:760px) calc(100vw - 40px), min(30vw, 450px)"
        elif source.parent.name == "lab-covers" and not re.search(r'-[0-9a-f]{12}-\d+\.webp$', source.name):
            widths = (480, 800, 1200)
            image_sizes = "(max-width:600px) calc(100vw - 40px), (max-width:900px) 45vw, 460px"
        elif re.fullmatch(r'(?:.+-hero(?:-v\d+)?|(?:section|topic)-[\w-]+)\.(?:png|webp)', source.name):
            widths = (480, 960, 1440)
        else:
            return None
        if source not in variants:
            digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
            paths = []
            with Image.open(source) as original:
                image = original.convert('RGBA') if 'A' in original.getbands() else original.convert('RGB')
                for width in widths:
                    target = source.with_name(f'{source.stem}-{digest}-{width}.webp')
                    if not target.exists():
                        height = round(image.height * width / image.width)
                        image.resize((width, height), Image.Resampling.LANCZOS).save(
                            target, format='WEBP', quality=84, method=6)
                    paths.append((width, target))
            variants[source] = paths
        return [(width, Path(os.path.relpath(path, page.parent)).as_posix())
                for width, path in variants[source]], image_sizes

    for page in output.rglob('*.html') if pages is None else pages:
        text = page.read_text(encoding='utf-8')
        # Limit rewriting to the website's templates, preserving embedded original HTML.
        if '<style data-design-system>' not in text and 'class="project-page"' not in text and 'class="labs-index"' not in text:
            continue
        card_sizes = ('(max-width:600px) calc(100vw - 40px), (max-width:900px) 45vw, (max-width:1159px) 32vw, 320px'
                      if 'class="subjects root-catalog"' in text else
                      '(max-width:600px) calc(100vw - 40px), (max-width:900px) 45vw, 360px'
                      if re.search(r'class="subjects (?:math-catalog|programming-catalog)"', text) else sizes)

        def image_tag(match):
            tag = match[0]
            src = re.search(r'\bsrc=("|\')([^"\']+)\1', tag)
            image = cover(src[2], page) if src else None
            if not image:
                return tag
            urls, image_sizes = image

            def attribute(name, value):
                nonlocal tag
                attr = name + '="' + escape(value, quote=True) + '"'
                pattern = r'\b' + name + r'\s*=\s*("[^\"]*"|\'[^\']*\')'
                if re.search(pattern, tag):
                    tag = re.sub(pattern, lambda _: attr, tag, count=1)
                else:
                    tag = tag[:-1] + ' ' + attr + '>'

            attribute('src', urls[1][1])
            attribute('srcset', ', '.join(f'{url} {width}w' for width, url in urls))
            attribute('sizes', image_sizes or (sizes if 'class="catalog-cover"' in tag else card_sizes))
            attribute('decoding', 'async')
            if 'loading=' not in tag:
                attribute('loading', 'eager')
            if 'fetchpriority=' not in tag:
                attribute('fetchpriority', 'low' if 'loading="lazy"' in tag else 'high')
            return tag

        text = re.sub(r'<img\b[^>]*>', image_tag, text)
        match = READER_CONFIG.search(text)
        if match:
            config = json.loads(match[2])
            for item, field in reader_cover_fields(config):
                image = cover(item.get(field, ''), page)
                if image:
                    item[field] = image[0][1][1]
            payload = json.dumps(config, ensure_ascii=False).replace('</', r'<\/')
            text = text[:match.start(2)] + payload + text[match.end(2):]
        page.write_text(text, encoding='utf-8', newline='\n')
    print(f'Optimized {len(variants)} referenced covers into responsive WebP images.')


def generate_calculus():
    ROOT = PAGE_ROOT / "calculus"
    NOTES = REPO / "数学/高等数学"
    CHAPTERS = [
        ("sec-limit", "第一章 极限与连续.md", "极限与连续", "从无限趋近，理解变化的起点。", ["极限方法", "无穷小", "连续性"]),
        ("sec-derivative", "第二章 导数与微分.md", "导数与微分", "以变化率与线性近似，刻画每一个瞬间。", ["导数定义", "链式法则", "高阶导数"]),
        ("sec-meanvalue", "第三章 微分中值定理与导数的应用.md", "中值定理与导数应用", "让局部的导数，解释整个区间的行为。", ["辅助函数", "泰勒展开", "图形与极值"]),
        ("sec-integral", "第四章 积分及其应用.md", "积分及其应用", "把微小的部分累加，得到整体的量。", ["换元与分部", "反常积分", "几何应用"]),
        ("sec-series", "第五章 无穷级数.md", "无穷级数", "从有限部分和，走向函数的无穷表达。", ["收敛判断", "幂级数", "傅里叶级数"]),
        ("sec-geometry", "第六章 向量代数与空间解析几何.md", "向量与空间解析几何", "用方向、位置与方程，搭建空间的语言。", ["点积与叉积", "平面与直线", "曲面"]),
        ("sec-multivariable", "第七章 多元函数的微分法及其应用.md", "多元微分与极值", "从一条曲线，走向多个方向的变化。", ["可微与偏导", "梯度", "条件极值"]),
        ("sec-multiple", "第八章 重积分.md", "重积分", "读懂区域，用合适的坐标完成累积。", ["积分次序", "坐标换元", "空间微元"]),
        ("sec-vectorcalculus", "第九章 曲线积分与曲面积分.md", "曲线积分与曲面积分", "沿曲线、穿曲面，连接边界与内部。", ["方向与通量", "三大公式", "奇点"]),
        ("sec-equation", "第十章 微分方程.md", "微分方程", "从变化的规律出发，寻找函数本身。", ["方程识别", "降阶", "特征根"]),
    ]
    TOPICS = [
        ("topic-limits", "极限计算方法选择与泰勒阶数.md", "极限方法与泰勒阶数", "先判断结构，再找到抵消后的首个非零项。", ["方法选择", "完整例题"]),
        ("topic-improper", "反常积分的拆分与收敛判断.md", "反常积分与主值", "分开检查每个问题端点，辨别收敛与对称主值。", ["瑕点", "收敛判断"]),
        ("topic-counterexamples", "多元极限与可微反例.md", "多元极限与可微反例", "用路径与统一估计，辨清关系链的方向。", ["路径", "反例"]),
        ("topic-theorems", "格林高斯斯托克斯公式的选择.md", "三大积分公式的选择", "检查区域、奇点与方向，再决定如何转化。", ["补线补面", "选公式"]),
        ("topic-power", "幂级数特殊题型.md", "幂级数特殊题型", "缺项、平移、端点与求和常数，一次理清。", ["收敛域", "求和函数"]),
        ("topic-conditions", "定理条件与反例速查.md", "定理条件与反例速查", "记住结论之前，先记住它为什么能用。", ["适用条件", "逆命题"]),
        ("topic-differentiability", "可微性证明.md", "可微性证明", "从函数值、偏导数到余项，按定义逐步验证。", ["分段函数", "定义证明"]),
        ("topic-rolle", "罗尔定理的使用.md", "罗尔定理构造", "把目标等式看作求导结果，反推辅助函数。", ["辅助函数", "存在性"]),
        ("topic-substitution", "二重积分换元法.md", "二重积分换元法", "让函数变简单，让区域变规则。", ["雅可比", "区域变换"]),
        ("topic-parity", "奇偶性.md", "积分中的奇偶性", "先看区域怎样对称，再看哪个变量变号。", ["对称", "化简"]),
        ("topic-elements", "积分微元辨析.md", "积分微元辨析", "在长度、弧长、面积与体积之间选对微元。", ["ds 与 dS", "通量"]),
        ("topic-extrema", "区域最值问题.md", "区域最值问题", "内部候选点与每条边界，都要逐一检查。", ["内部与边界", "候选点"]),
        ("topic-wallis", "华莱士公式.md", "华莱士公式", "用双阶乘计算三角函数幂次积分。", ["双阶乘", "区间对称"]),
        ("topic-centroid", "形心公式.md", "形心与质心", "用加权平均，表达图形与物体的中心。", ["几何应用", "对称性"]),
        ("topic-gauss", "高斯公式/高斯公式.md", "高斯公式与方向", "对照补面例题，区分上侧、内侧与外侧。", ["方向", "补面"]),
        ("topic-ode", "微分方程判断过程.md", "微分方程判断过程", "一阶先看形式，高阶再找降阶与特征根。", ["流程", "特解"]),
    ]

    FORMULAS = r"""## 极限与局部近似

    $$\frac{\sin x}{x}\to1,\quad\frac{\ln(1+x)}x\to1,\quad
    \frac{e^x-1}x\to1\qquad(x\to0).$$

    $$\sin x=x-\frac{x^3}{6}+o(x^3),\quad
    \ln(1+x)=x-\frac{x^2}{2}+o(x^2).$$

    ## 导数与变限积分

    $$\frac{dy}{dx}=\frac{dy}{du}\frac{du}{dx},\qquad
    \frac d{dx}\int_{\varphi(x)}^{\psi(x)}f(t)\,dt
    =f(\psi(x))\psi'(x)-f(\varphi(x))\varphi'(x).$$

    变限积分公式在被积函数连续、上下限可导等条件下使用。

    ## 积分计算

    $$\int u\,dv=uv-\int v\,du,\qquad
    \int_a^b f(x)\,dx=F(b)-F(a)\quad(F'=f,\ f\text{ 连续}).$$

    $$\int_0^{\pi/2}\sin^m x\cos^n x\,dx
    =\frac{(m-1)!!(n-1)!!}{(m+n)!!}
    \begin{cases}\pi/2,&m,n\text{ 均偶},\\1,&\text{其他情况}.\end{cases}$$

    最后一式要求 $m,n$ 为非负整数，约定 $(-1)!!=0!!=1$。

    ## 常见收敛条件

    $$\sum_{n=1}^\infty\frac1{n^p}\text{ 收敛}\iff p>1,\qquad
    \int_0^1\frac{dx}{x^p}\text{ 收敛}\iff p<1.$$

    ## 多元微分与梯度

    $$dz=f_x\,dx+f_y\,dy,\qquad
    D_{\boldsymbol e}f=\nabla f\cdot\boldsymbol e
    \quad(f\text{ 可微},\ |\boldsymbol e|=1).$$

    $$D=f_{xx}f_{yy}-f_{xy}^2.$$

    在驻点且邻域内有连续二阶偏导时，$D>0$ 配合 $f_{xx}$ 的符号判极小或极大；$D<0$ 为鞍点，$D=0$ 另行判断。

    ## 面积元与体积元

    $$dxdy=r\,drd\theta,\qquad
    dV=r^2\sin\varphi\,drd\varphi d\theta.$$

    $$dS=\sqrt{1+z_x^2+z_y^2}\,dxdy,\qquad
    dxdy=\left|\frac{\partial(x,y)}{\partial(u,v)}\right|dudv.$$

    ## 三大积分公式

    $$\oint_{\partial D}^{+}Pdx+Qdy=\iint_D(Q_x-P_y)\,dxdy.$$

    $$\oiint_{\partial\Omega,\text{外}}\boldsymbol F\cdot\boldsymbol n\,dS
    =\iiint_\Omega\nabla\cdot\boldsymbol F\,dV.$$

    $$\oint_{\partial\Sigma}^{+}\boldsymbol F\cdot d\boldsymbol r
    =\iint_\Sigma(\nabla\times\boldsymbol F)\cdot\boldsymbol n\,dS.$$

    检查边界、方向、区域内的光滑性与奇点，不能只看公式形式。

    ## 一阶线性与二阶常系数

    $$y'+P(x)y=Q(x),\qquad
    y=e^{-\int Pdx}\left[\int Qe^{\int Pdx}\,dx+C\right].$$

    $$y''+py'+qy=0\quad\longrightarrow\quad r^2+pr+q=0.$$

    相异实根对应两个指数解，二重实根对应 $(C_1+C_2x)e^{rx}$，共轭复根对应指数乘正弦、余弦。
    """


    def summaries():
        """提要的二级标题对应页面标题；内部三级标题提升一级。"""
        parts = re.split(r"(?m)^## (.+)\n", (ROOT / "速查提要.md").read_text(encoding="utf-8"))
        return {parts[i].strip(): re.sub(r"(?m)^### ", "## ", parts[i + 1])
                for i in range(1, len(parts), 2)}


    def render(source, prefix, source_path, routes):
        """先保护公式，再解析 Markdown，最后解析内部路由与相对图片。"""
        protected = []

        def math_token(match):
            raw = match.group()
            display = raw.startswith(("$$", r"\["))
            tex = raw[2:-2] if raw.startswith(("$$", r"\[", r"\(")) else raw[1:-1]
            tex = re.sub(r"(?m)^\s*> ?", "", tex).strip()
            delimiters = (r"\[", r"\]") if display else (r"\(", r"\)")
            cls = "math-display" if display else "math-inline"
            protected.append(f'<span class="{cls}">{html.escape(delimiters[0] + tex + delimiters[1])}</span>')
            return f"CALCULUSMATHTOKEN{len(protected)-1}END"

        pattern = r"\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|(?<!\\)\$(?!\$)[^\n$]+?(?<!\\)\$"
        source = re.sub(pattern, math_token, source)
        source = re.sub(r"==([^\n]+?)==", lambda m: m[1] if m[1].startswith("**") else "**" + m[1] + "**", source)
        md = MarkdownIt("commonmark", {"html": True, "breaks": False}).enable("table")

        def heading_open(tokens, idx, options, env):
            count = env.setdefault("heading_count", 0) + 1
            env["heading_count"] = count
            tokens[idx].attrSet("id", f"{prefix}-h{count}")
            return md.renderer.renderToken(tokens, idx, options, env)

        def local_target(url, is_image=False):
            parts = urlsplit(url)
            if parts.scheme or parts.netloc or not parts.path:
                return url
            target = (source_path.parent / unquote(parts.path)).resolve()
            if not is_image and target in routes and not parts.fragment:
                return "#" + routes[target]
            if not is_image and target == (NOTES / "README.md").resolve() and not parts.fragment:
                return "#overview"
            if is_image and target.is_file():
                # 将正文插图带入阅读资源，便于连同阅读页面文件夹一起离线使用。
                digest = hashlib.sha256(target.read_bytes()).hexdigest()[:10]
                copied = ROOT / "阅读资源" / "插图" / (digest + "-" + target.name)
                copied.parent.mkdir(parents=True, exist_ok=True)
                if not copied.exists() or copied.read_bytes() != target.read_bytes():
                    shutil.copyfile(target, copied)
                target = copied
            path = quote(Path(os.path.relpath(target, ROOT)).as_posix())
            return path + ("#" + parts.fragment if parts.fragment else "")

        def link_open(tokens, idx, options, env):
            tokens[idx].attrSet("href", local_target(tokens[idx].attrGet("href") or ""))
            return md.renderer.renderToken(tokens, idx, options, env)

        def image_rule(tokens, idx, options, env):
            tokens[idx].attrSet("src", local_target(tokens[idx].attrGet("src") or "", True))
            tokens[idx].attrSet("loading", "lazy")
            return md.renderer.image(tokens, idx, options, env)

        md.renderer.rules["heading_open"] = heading_open
        md.renderer.rules["link_open"] = link_open
        md.renderer.rules["image"] = image_rule
        out = md.render(source)
        for i, value in enumerate(protected):
            out = out.replace(f"CALCULUSMATHTOKEN{i}END", value)

        def admonition(match):
            kind = match[1].lower()
            label = {"note": "理解与联系", "tip": "解题提示", "warning": "易错提醒", "important": "关键结论"}[kind]
            return f'<blockquote class="callout {kind}"><p class="callout-label">{label}</p><p>'

        out = re.sub(r"<blockquote>\s*<p>\[!(NOTE|TIP|WARNING|IMPORTANT)\]\s*", admonition, out, flags=re.I)
        out = re.sub(r"<table>([\s\S]*?)</table>", r'<div class="table-scroll"><table>\1</table></div>', out)
        return out


    def build():
        entries = []
        for i, (ident, filename, title, desc, tags) in enumerate(CHAPTERS, 1):
            entries.append(dict(id=ident, number=f"{i:02}", kind="chapter", title=title,
                                description=desc, tags=tags, path=NOTES / "高等数学基础概念" / filename))
        for i, (ident, filename, title, desc, tags) in enumerate(TOPICS, 1):
            entries.append(dict(id=ident, number=f"T{i:02}", kind="topic", title=title,
                                description=desc, tags=tags, path=NOTES / "补充理解" / filename))
        entries.append(dict(id="sec-practice", number="30", kind="practice", title="章节自测与解析",
                            description="十章各三道题，先独立作答，再展开解析。",
                            tags=["30 道自测", "折叠解析", "错题记录"], path=NOTES / "题目" / "章节自测与解析.md"))
        routes = {entry["path"].resolve(): entry["id"] for entry in entries}
        quick = summaries()
        pages = []
        for entry in entries:
            path = entry["path"]
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"(?m)^ ?# [^\n]+\n", "", text, count=1)
            # 页面上已有同等的阅读导航，保留原笔记中的其他引用。
            text = re.sub(r"(?m)^> 配套阅读：[^\n]+\n", "", text)
            data = {key: value for key, value in entry.items() if key != "path"}
            data["source"] = quote(Path(os.path.relpath(path, ROOT)).as_posix())
            data["full"] = render(text, entry["id"] + "-full", path, routes)
            data["summary"] = render(quick[entry["title"]], entry["id"] + "-quick", ROOT / "速查提要.md", routes) if entry["kind"] == "chapter" else data["full"]
            data["search"] = re.sub(r"[#*$>\\{}]", " ", text)
            pages.append(data)
        formula = render(FORMULAS, "sec-formula-full", ROOT / "速查提要.md", routes)
        pages.append(dict(id="sec-formula", number="∑", kind="formula", title="公式速查",
                          description="把常用公式与适用条件，放在同一页。",
                          tags=["条件先行", "公式索引"], source="", full=formula, summary=formula, search=FORMULAS))
        payload = json.dumps(pages, ensure_ascii=False).replace("</", r"<\/")
        shell = read_template(ROOT / "阅读页模板.html")
        assert shell.count("<!--CHAPTER_DATA-->") == 1
        (ROOT / "速查笔记.html").write_text(shell.replace("<!--CHAPTER_DATA-->", payload), encoding="utf-8", newline="\n")
        print(f"Generated {len(CHAPTERS)} chapters, {len(TOPICS)} topics, 30 practice questions and a formula index.")

    FORMULAS = cleandoc(FORMULAS)
    build()


def generate_linear_algebra():
    ROOT = PAGE_ROOT / "linear-algebra"
    NOTES = REPO / '数学/线性代数/基础概念/笔记'
    CHAPTERS = [
        ('sec-det', '第一章 行列式.md', '行列式', '用一个数，理解可逆性与空间的伸缩。', ['余子式', '展开与变换', '计算方法']),
        ('sec-matrix', '第二章 矩阵.md', '矩阵', '把线性关系写成矩阵，把计算化为变换。', ['矩阵运算', '逆与伴随', '初等变换']),
        ('sec-vector', '第三章 向量组的线性相关性.md', '向量组', '识别独立方向，用最少的向量表达更多。', ['线性相关性', '秩与表示', '正交化']),
        ('sec-linsys', '第四章 线性方程组.md', '线性方程组', '从秩判断解，再用自由变量描述全部解。', ['解的判定', '基础解系', '参数讨论']),
        ('sec-diag', '第五章 矩阵相似对角化.md', '相似对角化', '找到合适的基，让变换的结构显现出来。', ['特征值', '相似与反例', '正交对角化']),
        ('sec-quad', '第六章 二次型.md', '二次型', '从平方项的符号，看清二次型的性质。', ['合同变换', '惯性指数', '正定与半正定']),
        ('sec-space', '第七章 线性空间与线性变换.md', '线性空间与变换', '用基、核与像，把前六章连成一个整体。', ['换基', '核与像', '正交投影']),
        ('sec-extra', '拓展阅读 Cayley–Hamilton、最小二乘与SVD.md', '拓展阅读', '连接矩阵计算、数据拟合与奇异值分解。', ['Cayley–Hamilton', '最小二乘', 'SVD']),
    ]

    SUMMARIES = {
        'sec-det': r'''## 先抓住三个关键点

    行列式是一个数。它既是计算工具，也能判断方阵是否可逆。

    > [!IMPORTANT]
    > 对 $n$ 阶方阵，$\det A\neq0\iff A$ 可逆 $\iff R(A)=n$。

    ## 计算时怎么选方法

    | 看到的结构 | 优先考虑 |
    |---|---|
    | 某行或某列零很多 | 按该行或列展开，保留 $(-1)^{i+j}$ |
    | 一般矩阵 | 倍加消元，化为三角形 |
    | 幂次逐行递增 | 范德蒙德行列式 |
    | 三对角结构 | 展开后建立递推，并写初值 |
    | 对角矩阵叠加相同常数 | 加边法 |

    ## 必记公式

    $$\det(kA)=k^n\det A,\qquad\det(AB)=\det A\det B.$$

    $$D_n=\prod_{1\leq i<j\leq n}(a_j-a_i)\quad\text{（范德蒙德）}.$$

    > [!WARNING]
    > 两行互换会变号；某一行乘 $k$，行列式才乘 $k$。一般没有 $\det(A+B)=\det A+\det B$ 的加法公式。

    ## 去完整笔记看例题

    稀疏行列式展开、加边法的逐步构造、三对角递推，以及常数项与系数之和的计算均已补全。
    ''',
        'sec-matrix': r'''## 先记住乘法的方向

    若 $A$ 是 $m\times n$，$B$ 是 $n\times p$，则 $AB$ 是 $m\times p$。乘积的第 $(i,j)$ 元是 $A$ 第 $i$ 行与 $B$ 第 $j$ 列的内积。

    > [!WARNING]
    > 矩阵乘法一般不交换，也不能仅凭 $A\neq O$ 就消去 $A$。

    ## 逆、转置与伴随

    $$ (AB)^{-1}=B^{-1}A^{-1},\qquad (AB)^\mathrm{T}=B^\mathrm{T}A^\mathrm{T}. $$

    $$AA^*=A^*A=\det(A)E,\qquad A^{-1}=\frac{A^*}{\det A}\quad(\det A\neq0).$$

    ## 初等变换的两种用途

    | 目标 | 操作 |
    |---|---|
    | 求逆矩阵 | 对 $(A\mid E)$ 只作行变换，化为 $(E\mid A^{-1})$ |
    | 求矩阵的秩 | 行变换化阶梯形，数非零行 |
    | 行变换 | 左乘初等矩阵 |
    | 列变换 | 右乘初等矩阵 |

    ## 分块计算的条件

    先确认每个子块的尺寸。三角分块行列式等于对角方块行列式之积；求逆时，对角块必须可逆，乘法顺序要保留。
    ''',
        'sec-vector': r'''## 线性无关，就是没有冗余方向

    $$c_1\alpha_1+\cdots+c_s\alpha_s=0\Longrightarrow c_1=\cdots=c_s=0.$$

    只要存在一组不全为零的系数使组合为零，就线性相关。向量的个数超过分量数时，必线性相关。

    ## 秩、极大无关组与表示

    把向量按列组成 $A$，作初等行变换得到阶梯形。非零行数是秩，主元列对应的**原向量**构成极大无关组。

    $$\beta\text{ 可由 }A\text{ 的列表示}\iff R(A)=R(A\mid\beta).$$

    > [!TIP]
    > 行变换保持列之间的线性关系；用线性无关组表示时，表示系数唯一。

    ## 正交化的本质：减去已知方向

    $$\beta_k=\alpha_k-\sum_{j<k}\frac{[\beta_j,\alpha_k]}{[\beta_j,\beta_j]}\beta_j,\qquad q_k=\frac{\beta_k}{\|\beta_k\|}.$$

    > [!WARNING]
    > 投影方向要用已经正交化的 $\beta_j$；正交化完成后还要单位化。

    ## 完整例题

    完整笔记包含：四个向量的秩与极大无关组、可表示与不可表示的对照，以及三个向量的 Schmidt 正交化全过程。
    ''',
        'sec-linsys': r'''## 先比较秩，再讨论解

    设 $A$ 有 $n$ 列，即 $n$ 个未知量。

    | 条件 | 结论 |
    |---|---|
    | $R(A)<R(A\mid b)$ | 无解 |
    | $R(A)=R(A\mid b)=n$ | 唯一解 |
    | $R(A)=R(A\mid b)=r<n$ | 无穷多解，$n-r$ 个自由参数 |

    ## 通解的结构

    $$\boxed{x=\eta_0+c_1\xi_1+\cdots+c_{n-r}\xi_{n-r}.}$$

    $\eta_0$ 是一个特解，$\xi_i$ 构成齐次导出组的基础解系。分别检查 $A\eta_0=b$ 和 $A\xi_i=0$。

    ## 从行最简形构造基础解系

    1. 主元列对应主元变量，其他列对应自由变量。
    2. 将主元变量用自由变量表示。
    3. 在齐次组中，让自由变量依次取单位向量，读出基础解系。
    4. 非齐次组可令自由变量全为零，取一个特解。

    > [!WARNING]
    > 含参数消元时，先讨论可能为零的主元，再作除法。方阵行列式为零，并不能直接判定无解。

    ## 完整例题

    四未知量方程组：从消元到两个基础解向量；含参数方程组：分别出现唯一解、无穷多解和无解的三个分支。
    ''',
        'sec-diag': r'''## 特征向量，给出不改变方向的轴

    $$A\xi=\lambda\xi,\qquad\xi\neq0.$$

    先解 $\det(\lambda E-A)=0$，再对每个特征值求 $(A-\lambda E)x=0$ 的基础解系。

    ## 可对角化的真正条件

    > [!IMPORTANT]
    > 在所讨论的数域内，$n$ 阶矩阵可对角化，当且仅当有 $n$ 个线性无关的特征向量。重根要检查几何重数。

    $$P^{-1}AP=\Lambda,\qquad A^k=P\Lambda^kP^{-1}.$$

    ## 一个必须会的反例

    $$J=\begin{pmatrix}1&1\\0&1\end{pmatrix}.$$

    特征值 $1$ 是二重根，但其特征子空间只有一维，故不可对角化。它与 $E_2$ 特征值相同，但不相似。

    ## 实对称矩阵更进一步

    实对称矩阵的特征值全为实数，不同特征值的特征向量正交，且一定可以正交对角化：

    $$Q^\mathrm{T}AQ=\Lambda,\qquad Q^\mathrm{T}Q=E.$$

    完整例题用特征值 $1,3,3$ 的矩阵，演示重根内正交化、单位化和矩阵幂计算；第六章继续使用它。
    ''',
        'sec-quad': r'''## 二次型，用实对称矩阵表示

    $$f(x)=x^\mathrm{T}Ax.$$

    平方项系数放在对角线；交叉项系数除以 $2$，放在两个对称位置。

    ## 标准形与规范形

    作 $x=Cy$ 后，矩阵变成 $C^\mathrm{T}AC$，这是合同变换。正交变换给出以特征值为系数的标准形，再通过可逆缩放得到系数为 $1,-1,0$ 的规范形。

    ## 判定正定与半正定

    | 性质 | 实对称矩阵的等价条件 |
    |---|---|
    | 正定 | 特征值全正；或各阶顺序主子式全正 |
    | 负定 | 特征值全负；或顺序主子式奇负偶正 |
    | 半正定 | 特征值均非负；或所有主子式非负 |
    | 不定 | 既有正特征值，也有负特征值 |

    > [!WARNING]
    > 行列式大于零不能反推正定。半正定必须检查**所有主子式**，只看顺序主子式非负不够。

    ## 贯通例题与应用

    $$2x_1^2+2x_2^2+3x_3^2+2x_1x_2\ \xrightarrow{x=Qy}\ y_1^2+3y_2^2+3y_3^2.$$

    完整笔记继续化规范形，并用特征值、顺序主子式与配方交叉判断。用 Hessian 判断极值时，还需该点是内点、函数在其邻域二阶连续可微，并先检查驻点条件 $\nabla f(x_0)=0$。
    ''',
        'sec-space': r'''## 基是坐标的参照，换基解释相似

    若新基＝旧基乘 $C$，则旧坐标 $x$ 与新坐标 $y$ 满足

    $$x=Cy,\qquad B=C^{-1}AC.$$

    $A,B$ 是同一线性变换在两组基下的矩阵。

    ## 核与像，连接空间和方程组

    $$\ker T=\{v:T(v)=0\},\qquad\operatorname{Im}T=\{T(v):v\in V\}.$$

    $$\boxed{\dim\ker T+\dim\operatorname{Im}T=\dim V.}$$

    对 $T(x)=Ax$，核就是齐次解空间，像就是列空间。核为零等价于单射，像等于目标空间等价于满射。

    ## 子空间的和、交与直和

    $$\dim(U+W)=\dim U+\dim W-\dim(U\cap W).$$

    $U\cap W=\{0\}$ 时，$U+W$ 是直和，每个向量的分解唯一。

    ## 正交投影：空间里最近的点

    若 $Q$ 的列是 $U$ 的规范正交基，则

    $$p=QQ^\mathrm{T}x,\qquad x-p\in U^\perp.$$

    若基矩阵 $M$ 非空、列满秩但不正交，使用 $p=M(M^\mathrm{T}M)^{-1}M^\mathrm{T}x$。

    完整笔记还包括换基计算、核与像例题、到平面的投影，以及矩阵四个基本子空间的对照表。
    ''',
        'sec-extra': r'''## 矩阵满足自己的特征方程

    若 $p(\lambda)=\det(\lambda E-A)$，则 Cayley–Hamilton 定理给出 $p(A)=O$。它可以降低矩阵幂的次数，也可在矩阵可逆时求逆。

    ## 没有精确解，仍然能求最佳拟合

    最小二乘解使 $\|Ax-b\|^2$ 最小，其正规方程为

    $$A^\mathrm{T}A\hat x=A^\mathrm{T}b.$$

    若 $A$ 列满秩，解唯一。几何上，$A\hat x$ 就是 $b$ 到列空间的正交投影。

    ## SVD：从方阵走向一般矩阵

    $$A=U\Sigma V^\mathrm{T}.$$

    任意实矩阵都存在 SVD，奇异值均非负，正奇异值的个数等于秩。对实对称矩阵，奇异值是特征值的绝对值。

    ## 完整例题

    用特征方程计算矩阵幂和逆；拟合三个点的最佳直线；秩为一的矩阵的 SVD、伪逆与最小范数解。
    ''',
    }

    FORMULAS = r'''## 可逆性

    $$\det A\neq0\iff R(A)=n\iff A\text{ 可逆}\iff Ax=0\text{ 只有零解}.$$

    这里 $A$ 为 $n$ 阶方阵。

    ## 线性表示与通解

    $$Ax=b\text{ 有解}\iff R(A)=R(A\mid b).$$

    $$x=\eta_0+\sum_{i=1}^{n-r}c_i\xi_i,\qquad \dim\ker A=n-R(A).$$

    ## 相似、合同与换基

    $$B=P^{-1}AP\quad\text{（相似）},\qquad B=C^\mathrm{T}AC\quad\text{（合同）}.$$

    $$\text{新基}=\text{旧基}\cdot C,\quad x=Cy,\quad B=C^{-1}AC.$$

    ## 特征值与正交对角化

    $$\sum_i\lambda_i=\operatorname{tr}A,\qquad\prod_i\lambda_i=\det A.$$

    $$Q^\mathrm{T}AQ=\Lambda,\quad A^k=Q\Lambda^kQ^\mathrm{T}\quad(A\text{ 实对称}).$$

    ## 维数与投影

    $$\dim\ker T+\dim\operatorname{Im}T=\dim V.$$

    $$\dim(U+W)=\dim U+\dim W-\dim(U\cap W).$$

    $$\operatorname{proj}_U x=QQ^\mathrm{T}x\quad(Q\text{ 的列为 }U\text{ 的规范正交基}).$$
    '''


    def render(source, prefix):
        """先保护 LaTeX，避免 Markdown 把矩阵换行和竖线当作排版符号。"""
        protected = []

        def math_token(match):
            raw = match.group()
            display = raw.startswith(('$$', r'\['))
            tex = raw[2:-2] if raw.startswith(('$$', r'\[', r'\(')) else raw[1:-1]
            tex = re.sub(r'(?m)^\s*> ?', '', tex).strip()
            delimiters = (r'\[', r'\]') if display else (r'\(', r'\)')
            cls = 'math-display' if display else 'math-inline'
            protected.append(f'<span class="{cls}">{html.escape(delimiters[0] + tex + delimiters[1])}</span>')
            return f'MATHPLACEHOLDER{len(protected)-1}END'

        pattern = r'\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|(?<!\\)\$(?!\$)[^\n$]+?(?<!\\)\$'
        source = re.sub(pattern, math_token, source)
        source = re.sub(r'==([^\n]+?)==', lambda m: m[1] if m[1].startswith('**') else '**'+m[1]+'**', source)
        md = MarkdownIt('commonmark', {'html': True, 'breaks': False}).enable('table')

        def heading_open(tokens, idx, options, env):
            token = tokens[idx]
            count = env.setdefault('heading_count', 0) + 1
            env['heading_count'] = count
            token.attrSet('id', f'{prefix}-h{count}')
            return md.renderer.renderToken(tokens, idx, options, env)

        def fence(tokens, idx, options, env):
            if tokens[idx].info.strip() == 'mermaid':
                if '只有零解' in tokens[idx].content:
                    return '<div class="concept-chain"><span>只有零解</span><b>↔</b><span>满秩</span><b>↔</b><span>可逆</span><b>↔</b><span>det A ≠ 0</span></div>'
                return '<div class="concept-chain"><span>正交相似</span><b>→</b><span>相似 / 合同</span><b>→</b><span>等价</span><b>→</b><span>等秩</span></div>'
            return '<pre><code>' + html.escape(tokens[idx].content) + '</code></pre>'

        md.renderer.rules['heading_open'] = heading_open
        md.renderer.rules['fence'] = fence
        out = md.render(source)
        for i, value in enumerate(protected):
            out = out.replace(f'MATHPLACEHOLDER{i}END', value)

        def admonition(match):
            kind = match[1].lower()
            label = {'note': '理解与联系', 'tip': '解题提示', 'warning': '易错提醒', 'important': '关键结论'}.get(kind, '笔记')
            return f'<blockquote class="callout {kind}"><p class="callout-label">{label}</p><p>'

        out = re.sub(r'<blockquote>\s*<p>\[!(NOTE|TIP|WARNING|IMPORTANT)\]\s*', admonition, out, flags=re.I)
        out = re.sub(r'<table>([\s\S]*?)</table>', r'<div class="table-scroll"><table>\1</table></div>', out)
        note_prefix = quote(Path(os.path.relpath(NOTES, ROOT)).as_posix()) + "/"
        out = re.sub(r'href="([^"#:/]+\.md)"', lambda m: 'href="' + note_prefix + quote(unquote(m[1])) + '"', out)
        return out


    def build():
        chapters = []
        for index, (ident, filename, title, desc, tags) in enumerate(CHAPTERS):
            text = (NOTES / filename).read_text(encoding='utf-8')
            text = re.sub(r'^# .*?\n', '', text, count=1)
            text = re.sub(r'^> \*\*本章主线\*\*.*\n(?:>.*\n)*', '', text, count=1, flags=re.M)
            text = re.sub(r'\n\*\*章节导航\*\*[^\n]*\n?', '\n', text)
            chapters.append({
                'id': ident, 'number': f'{index+1:02}', 'title': title, 'description': desc, 'tags': tags,
                'source': quote(Path(os.path.relpath(NOTES / filename, ROOT)).as_posix()),
                'summary': render(SUMMARIES[ident], ident+'-quick'),
                'full': render(text, ident+'-full'),
                'search': re.sub(r'[#*$>\\{}]', ' ', text),
            })
        chapters.append({'id': 'sec-formula', 'number': '∑', 'title': '公式速查', 'description': '把最常用的结论，放在同一页。', 'tags': ['条件先行', '联系记忆'], 'source': '', 'summary': render(FORMULAS, 'formulas'), 'full': render(FORMULAS, 'formulas'), 'search': FORMULAS})
        payload = json.dumps(chapters, ensure_ascii=False).replace('</', r'<\/')
        shell = read_template(ROOT / '阅读页模板.html')
        (ROOT / '速查笔记.html').write_text(shell.replace('<!--CHAPTER_DATA-->', payload), encoding='utf-8', newline='\n')
        print(f'已生成速查笔记.html：{len(CHAPTERS)} 篇笔记 + 公式速查')

    SUMMARIES = {key: cleandoc(value) for key, value in SUMMARIES.items()}
    FORMULAS = cleandoc(FORMULAS)
    build()


DISCRETE = PAGE_ROOT / "discrete-math"
DISCRETE_NOTES = REPO / "数学/离散数学"
CALCULUS_ASSETS = PAGE_ROOT / "calculus/阅读资源"


def copy_mathjax(destination):
    math = destination / "mathjax"
    math.mkdir(exist_ok=True)
    for name in ("tex-svg.js", "LICENSE"):
        shutil.copyfile(CALCULUS_ASSETS / name, math / name)
    shutil.copytree(CALCULUS_ASSETS / "input", math / "input", dirs_exist_ok=True)


def enable_reader_math(md):
    """Parse math as Markdown tokens so examples in code remain literal."""
    def inline(state, silent):
        start = state.pos
        opening = r"\(" if state.src.startswith(r"\(", start) else "$"
        if not state.src.startswith(opening, start) or state.src.startswith("$$", start):
            return False
        closing = r"\)" if opening == r"\(" else "$"
        content_start = start + len(opening)
        if content_start >= state.posMax or (opening == "$" and state.src[content_start].isspace()):
            return False
        end = content_start
        while True:
            end = state.src.find(closing, end)
            if end < 0 or end >= state.posMax:
                return False
            if state.src[end - 1] != "\\":
                break
            end += len(closing)
        content = state.src[content_start:end]
        if not content.strip() or "\n" in content or (opening == "$" and content[-1].isspace()):
            return False
        if not silent:
            token = state.push("math_inline", "", 0)
            token.content = content.strip()
        state.pos = end + len(closing)
        return True

    def block(state, start_line, end_line, silent):
        if state.sCount[start_line] - state.blkIndent >= 4:
            return False
        line = state.src[state.bMarks[start_line] + state.tShift[start_line]:state.eMarks[start_line]]
        opening = r"\[" if line.startswith(r"\[") else "$$"
        if not line.startswith(opening):
            return False
        closing = r"\]" if opening == r"\[" else "$$"
        content = line[len(opening):]
        next_line = start_line
        if content.rstrip().endswith(closing):
            parts = [content.rstrip()[:-len(closing)]]
        else:
            parts = [content]
            for next_line in range(start_line + 1, end_line):
                line = state.src[state.bMarks[next_line] + state.tShift[next_line]:state.eMarks[next_line]]
                if line.strip() and state.sCount[next_line] < state.blkIndent:
                    return False
                # Markdown previews also accept the closing delimiter after TeX.
                if line.rstrip().endswith(closing):
                    parts.append(line.rstrip()[:-len(closing)])
                    break
                parts.append(line)
            else:
                return False
        if silent:
            return True
        token = state.push("math_block", "", 0)
        token.block = True
        token.map = [start_line, next_line + 1]
        token.content = "\n".join(parts).strip()
        state.line = next_line + 1
        return True

    md.inline.ruler.before("escape", "reader_math", inline)
    md.block.ruler.before("fence", "reader_math", block, {"alt": ["paragraph", "reference", "blockquote", "list"]})
    md.renderer.rules["math_inline"] = lambda tokens, index, options, env: (
        '<span class="math-inline">' + escape(r"\(" + tokens[index].content + r"\)") + '</span>')
    md.renderer.rules["math_block"] = lambda tokens, index, options, env: (
        '<div class="math-display">' + escape(r"\[" + tokens[index].content + r"\]") + '</div>\n')


def render_callout_labels(markup, *, note="补充理解", tip="使用提示"):
    labels = {"note": note, "tip": tip, "warning": "易错提醒",
              "important": "关键结论", "caution": "注意事项", "example": "示例"}
    return re.sub(
        r"(<blockquote>\s*<p>)\[!(NOTE|TIP|WARNING|IMPORTANT|CAUTION|EXAMPLE)\](?=\s|</p>)",
        lambda match: match[1] + f"<strong>{labels[match[2].lower()]}</strong>",
        markup, flags=re.I,
    )


def render_discrete(text, ident):
    text = re.sub(r"\A---\n[\s\S]*?\n---\n", "", text)
    protected = []

    def math(match):
        raw = match[0]
        display = raw.startswith(("$$", r"\["))
        tex = raw[2:-2] if raw.startswith(("$$", r"\[", r"\(")) else raw[1:-1]
        tex = re.sub(r"(?m)^\s*> ?", "", tex).strip()
        pair = (r"\[", r"\]") if display else (r"\(", r"\)")
        cls = "math-display" if display else "math-inline"
        protected.append(f'<span class="{cls}">{html.escape(pair[0]+tex+pair[1])}</span>')
        return f"DISCRETEMATH{len(protected)-1}TOKEN"

    text = re.sub(r"\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|(?<!\\)\$(?!\$)[^\n$]+?(?<!\\)\$", math, text)
    text = re.sub(r"==([^\n]+?)==", r"<mark>\1</mark>", text)
    md = MarkdownIt("commonmark", {"html": True}).enable("table")

    def heading(tokens, idx, options, env):
        env["headings"] = env.get("headings", 0) + 1
        tokens[idx].attrSet("id", f'{ident}-h{env["headings"]}')
        return md.renderer.renderToken(tokens, idx, options, env)

    md.renderer.rules["heading_open"] = heading
    result = md.render(text)
    for i, value in enumerate(protected):
        result = result.replace(f"DISCRETEMATH{i}TOKEN", value)
    result = re.sub(r"<table>([\s\S]*?)</table>", r'<div class="table-scroll"><table>\1</table></div>', result)
    return render_callout_labels(result, note="理解与联系", tip="解题提示")


def build_discrete(output, github, branch):
    dest = output / "discrete-math"
    dest.mkdir(parents=True, exist_ok=True)
    courseware = dest / "courseware"
    courseware.mkdir(exist_ok=True)
    pages = []

    def original(path):
        return f"{github}/blob/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}"

    def pdf(ident, title, group, path, source=None, description="课堂课件 · 保留原始排版", kind="courseware"):
        target = courseware / (ident + ".pdf")
        shutil.copyfile(path, target)
        pages.append(dict(id=ident, title=title, group=group, kind=kind, pdf="courseware/"+target.name,
                          source=original(source or path), description=description,
                          search=title+" "+group))

    lecture_titles = ["导论：离散数学与课程概览", "命题、联结词与真值", "命题公式与符号化",
                      "重言式与重言蕴涵", "等价公式", "范式", "直接推理与条件论证", "反证法", "逻辑推理习题课"]
    logic_files = sorted((DISCRETE_NOTES / "离散数学概念/章节课件/1数理逻辑").glob("*.pdf"))
    for title, path in zip(lecture_titles, logic_files, strict=True):
        number = "00" if path.name.startswith("CH0") else re.match(r"CH1-(\d)", path.name)[1].zfill(2)
        pdf("logic-"+number, title, "01 / 命题逻辑", path)

    for ident, title, group, name in [
        ("predicates", "谓词逻辑", "02 / 谓词逻辑", "2谓词逻辑.pdf"),
        ("sets", "集合论基础", "03 / 集合论基础", "3集合论基础.pdf"),
        ("relations", "二元关系", "04 / 二元关系", "4二元关系(1).pdf"),
        ("functions", "函数", "05 / 函数", "5函数.pdf"),
        ("graphs", "图论", "08 / 图论", "8图论(1).pdf"),
    ]:
        pdf(ident, title, group, DISCRETE_NOTES / "离散数学概念/章节课件" / name)
    pdf("review", "课程总复习", "复习 / 总览", DISCRETE_NOTES / "离散数学概念/总复习.pdf")

    quick = DISCRETE_NOTES / "离散数学概念/速查笔记.md"
    quick_text = re.sub(r"(?m)^## 第[一二三]篇 [^\n]*\n", "", quick.read_text(encoding="utf-8"))
    parts = re.split(r"(?m)(?=^## (?:第[一二三四五六]章|附录))", quick_text)[1:]

    def note(ident, title, group, path, text=None, kind="note"):
        text = path.read_text(encoding="utf-8") if text is None else text
        text = re.sub(r"\A\s*#{1,2} [^\n]+\n", "", text, count=1)
        if kind == "practice":
            pieces = re.split(r"(?m)^#{1,2} (?:第二部分：参考答案|参考答案[^\n]*)\n", text, maxsplit=1)
            body = render_discrete(pieces[0], ident)
            if len(pieces) == 2:
                body += '<details class="answers"><summary>展开参考答案与解析</summary>' + render_discrete(pieces[1], ident+"-answers") + '</details>'
        else:
            body = render_discrete(text, ident)
        pages.append(dict(id=ident, title=title, group=group, kind=kind, full=body, summary=body,
                          source=original(path), search=text, description="个人笔记 · 概念、条件与推理" if kind=="note" else "先独立作答，再展开解析"))

    for i, part in enumerate(parts, 1):
        title = re.match(r"## (.*)", part)[1].replace("**", "")
        note(f"note-{i}", title, "速查 / 章节笔记", quick, part)
    for ident, title, name in [("symbolization", "谓词符号化与证明", "命题符号化.md"),
                               ("warshall", "Warshall 算法", "Warshall算法.md"),
                               ("supplement", "图论补充与学习记录", "杂项.md")]:
        note(ident, title, "补充 / 理解与辨析", DISCRETE_NOTES / "补充理解" / name)
    for ident, title, name in [("practice-logic", "命题与谓词逻辑综合练习", "数理逻辑习题1.md"),
                               ("practice-sets", "集合与二元关系测试", "集合与关系习题1.md"),
                               ("practice-graphs", "图论一小时测试", "图论.md"),
                               ("practice-1", "离散数学一小时测验", "离散数学习题1.md"),
                               ("practice-2", "全课程综合阶段测试", "离散数学习题2.md")]:
        note(ident, title, "练习 / 自测与解析", DISCRETE_NOTES / "习题" / name, kind="practice")
    for year, name in [(2010,"东北大学2010离散数学试题A(1)(1).pdf"),
                        (2011,"东北大学软件学院离散数学期末试题2011(1)(1).pdf")]:
        scan = DISCRETE_NOTES / "习题" / name
        searchable = scan.with_name(f"东北大学{year}年离散数学期末试卷-OCR.pdf")
        pdf(f"exam-{year}", f"东北大学 {year} 年期末试卷", "试卷 / 历年 PDF", searchable,
            source=scan, description="历年试卷 · OCR 可搜索版", kind="exam")
        pages[-1]["ocr"] = True

    payload = json.dumps(pages, ensure_ascii=False).replace("</", r"<\/")
    template = read_template(DISCRETE / "index.html")
    template = template.replace("<!--CHAPTER_DATA-->", payload)
    template = template.replace("<!--ARCHIVE_URL-->", original(DISCRETE_NOTES / "习题/离散数学历年考试卷子.rar"))
    template = template.replace("<!--SOURCE_URL-->", f"{github}/tree/{quote(branch, safe='')}/{quote('数学/离散数学')}")
    (dest / "index.html").write_text(template, encoding="utf-8", newline="\n")
    for name in ("discrete-math-hero.webp",):
        shutil.copyfile(DISCRETE / name, dest / name)
    copy_mathjax(dest)

    vendor = output / "pdfjs"
    vendor.mkdir(exist_ok=True)
    with zipfile.ZipFile(DISCRETE.parent / "vendor/pdfjs-5.4.624-dist.zip") as archive:
        for entry in archive.infolist():
            if entry.is_dir() or entry.filename.endswith(".map"):
                continue
            if not (vendor / entry.filename).resolve().is_relative_to(vendor.resolve()):
                raise ValueError("PDF.js archive contains an unsafe path")
            archive.extract(entry, vendor)
    print(f"Packaged discrete-math: {len(pages)} sections, 17 PDFs, 9 Markdown sources.")



def build_algorithms(output, github, branch, labs=()):
    """Reuse the site renderer for course chapters, contest notes and resources."""
    root = REPO / "算法"
    competition = root / "算法竞赛（C与C++）"
    destination = output / "algorithms"
    destination.mkdir(parents=True, exist_ok=True)
    pages, routes = [], {}
    folder_order = {name: index for index, name in enumerate((
        "大一寒假集训", "动态规划", "高精度", "排序", "数据结构",
        "数学", "搜索与树", "贪心算法", "图论", "杂项",
    ))}
    folders = sorted(
        (path for path in competition.iterdir() if path.is_dir() and not path.name.startswith(".")),
        key=lambda path: (folder_order.get(path.name, len(folder_order)), path.name),
    )
    competition_folders = {
        path.name: dict(id="competition-"+hashlib.sha256(path.name.encode()).hexdigest()[:12],
                        title=path.name, entries=[],
                        source=f"{github}/tree/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}")
        for path in folders
    }

    def add_to_competition_folder(path, ident):
        if path.is_relative_to(competition):
            folder = competition_folders.get(path.relative_to(competition).parts[0])
            if folder and ident not in folder["entries"]:
                folder["entries"].append(ident)

    def original(path):
        return f"{github}/blob/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}"

    def add(ident, title, group, path, kind="topic", text=None, description="概念、思路与代码实现"):
        body = path.read_text(encoding="utf-8-sig") if text is None else text
        if not body.strip():
            return
        entry = dict(id=ident, title=title, group=group, path=path, text=body,
                     kind=kind, description=description, source=original(path))
        pages.append(entry)
        routes.setdefault(path.resolve(), ident)
        add_to_competition_folder(path, ident)

    topics = [
        ("bubble", "冒泡排序", "排序", "排序/冒泡排序.md"),
        ("insertion", "插入排序", "排序", "排序/插入排序.md"),
        ("selection", "选择排序", "排序", "排序/选择排序.md"),
        ("search", "DFS 与 BFS", "搜索与树", "搜索与树/DFS,BFS/dfs,bfs使用场景.md"),
        ("bst", "有序数组与平衡搜索树", "搜索与树", "搜索与树/树/平衡二叉搜索树.md"),
        ("floyd", "Floyd 最短路径", "图论", "图论/Floyd/Floyd.md"),
        ("monotonic", "单调栈", "数据结构", "数据结构/单调栈.md"),
        ("dp-count", "动态规划：组合与排列", "动态规划", "动态规划/分析组合数与排列数.md"),
        ("johnson", "Johnson 双机调度", "贪心", "贪心算法/Johnson rule.md"),
        ("bigint", "高精度整数运算", "高精度", "高精度/高精度.md"),
        ("sieve", "素数与筛法", "数学", "数学/素数.md"),
        ("newton", "牛顿迭代法", "数学", "数学/牛顿迭代法.md"),
        ("bits", "位运算：颠倒位与计数", "数学", "数学/位运算/颠倒位 & 统计“1”的个数.md"),
        ("gcd", "GCD 与 LCM", "基础方法", "杂项/GCD LCM.md"),
        ("josephus", "约瑟夫环", "基础方法", "杂项/约瑟夫环问题.md"),
        ("postfix", "逆波兰表示法", "基础方法", "杂项/逆波兰表示法.md"),
        ("enumeration", "枚举与不降原则", "基础方法", "杂项/枚举/不降原则.md"),
    ]
    for ident, title, group, path in topics:
        add(ident, title, "专题 / "+group, competition / path)
    for ident, title, path in [("code-kmp", "KMP 字符串匹配源码", "杂项/KMP/KMP.c"),
                               ("code-floyd", "Floyd 完整源码", "图论/Floyd/Floyd.cpp")]:
        path = competition / path
        language = "c" if path.suffix == ".c" else "cpp"
        add(ident, title, "源码 / C 与 C++", path, kind="code",
            text="```"+language+"\n"+path.read_text(encoding="utf-8")+"\n```",
            description="完整示例 · 支持复制代码")
    for ident, title, path in [
        ("practice-search", "搜索题单与池塘计数", "搜索与树/DFS,BFS/例题"),
        ("practice-binary", "二分搜索题单", "搜索与树/二分搜索/例题"),
        ("practice-graph", "图论题单", "图论/例题"),
        ("practice-dp", "动态规划题单", "动态规划/例题"),
        ("practice-data", "数据结构题单", "数据结构/例题.md"),
        ("practice-math", "数学题单", "数学/例题"),
        ("practice-bigint", "高精度题单与平方差", "高精度/例题"),
        ("practice-enumeration", "枚举题单", "杂项/枚举/例题"),
    ]:
        add(ident, title, "习题 / 分类题单", competition / path, kind="practice",
            description="按方法练习 · 原题链接与已有题解")

    for lab in labs:
        if lab.subject == "算法" and lab.note.resolve() not in routes:
            relative = lab.note.relative_to(root).as_posix()
            ident = "topic-" + hashlib.sha256(relative.encode()).hexdigest()[:12]
            add(ident, lab.note.stem, "交互式实验", lab.note)

    def render(text, ident, source):
        code = []

        def fence(match):
            language = match[1].strip() or "text"
            snippet = match[2].rstrip("\n")
            code.append('<figure class="code-block"><figcaption><span>'+escape(language.upper())+
                        '</span><button class="copy-code" type="button" aria-label="复制代码">复制代码</button></figcaption>'+
                        '<pre><code class="language-'+escape(language, quote=True)+'">'+escape(snippet)+'</code></pre></figure>')
            return "\nALGORITHMCODE"+str(len(code)-1)+"TOKEN\n"

        text = re.sub(r"(?m)^```([^\n]*)\n([\s\S]*?)^```\s*$", fence, text)
        text = re.sub(r"\A\s*#{1,2} [^\n]+\n", "", text, count=1)
        text = re.sub(r"(?m)^(\d+)\.\s*(?=https?://)", r"\1. ", text)
        # The raw question lists contain URLs without Markdown link syntax.
        text = re.sub(r'''(?<![(<"'])https?://[^\s<>()\u3000-\u9fff\uff00-\uffef]+''',
                      lambda match: '<'+match[0]+'>', text)
        result = render_discrete(text, ident)
        for index, block in enumerate(code):
            result = result.replace('<p>ALGORITHMCODE'+str(index)+'TOKEN</p>', block)

        def local_link(match):
            url = match["url"]
            parts = urlsplit(url)
            if not parts.scheme and not parts.netloc and parts.path:
                target = (source.parent / unquote(parts.path)).resolve()
                if target in routes:
                    url = "#"+routes[target]
                elif target.is_file() and target.is_relative_to(REPO):
                    url = original(target)
                else:
                    raise FileNotFoundError(f"Algorithm note link is missing: {source}: {url}")
            return match["prefix"]+match["q"]+url+match["q"]

        return HREF.sub(local_link, result)

    def package_pdf(path, ident):
        target = destination / "courseware" / (ident + ".pdf")
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(path, target)
        return "courseware/" + target.name

    course = root / "数据结构与算法（C语言版）/课件"
    source_dir = course.parent / "补充代码"
    examples = {}
    for example in json.loads((source_dir / "用例.json").read_text(encoding="utf-8")):
        chapter = example.pop("chapter")
        code_path = source_dir / (example.pop("source") + ".c")
        example["code"] = code_path.read_text(encoding="utf-8")
        examples.setdefault(chapter, []).append(example)
    chapters = [
        ("一", "绪论", "概念、结构与复杂度"),
        ("二", "线性表", "顺序表、链表与操作"),
        ("三", "栈和队列", "递归、缓冲与表达式"),
        ("四", "串", "模式匹配与 KMP"),
        ("五", "数组与广义表", "存储映射与压缩"),
        ("六", "树和二叉树", "遍历、构造与编码"),
        ("七", "图", "遍历、最短路径与生成树"),
        ("八", "查找", "有序结构与散列"),
        ("九", "排序", "效率、空间与稳定性"),
    ]
    course_paths = set()
    course_pages = []
    for index, (number, title, description) in enumerate(chapters, 1):
        matches = sorted(course.glob(f"第{number}章+*.pdf"))
        if len(matches) != 1:
            raise ValueError(f"Expected one PDF for 第{number}章 in {course}, found {len(matches)}")
        path = matches[0]
        course_paths.add(path)
        ident = f"chapter-{index}"
        routes[path.resolve()] = ident
        course_pages.append(dict(id=ident, title=f"第{number}章 {title}", group="课程 / 数据结构与算法",
                                 kind="chapter", format="PDF", source=original(path), search=description,
                                 description=description, pdf=package_pdf(path, ident),
                                 examples=examples.get(index, [])))
    pages = course_pages + pages

    # Identical supplemental files share one web entry, including a PDF
    # reading copy keyed by the original file's digest when available.
    reading_pdfs = PAGE_ROOT / "algorithms" / "reading-pdfs"
    seen = {}
    materials = [p for p in root.rglob("*")
                 if p.suffix.lower() in (".pdf", ".pptx", ".docx")
                 and p.with_suffix(".pdf") not in course_paths and not p.name.startswith("~$")]
    for path in sorted(materials, key=lambda p: ("数据结构与算法（C语言版）" not in p.parts, p.as_posix())):
        digest = reading_digest(path)
        if digest in seen:
            routes[path.resolve()] = seen[digest]
            add_to_competition_folder(path, seen[digest])
            continue
        ident = "material-"+digest[:10]
        seen[digest] = ident
        routes[path.resolve()] = ident
        add_to_competition_folder(path, ident)
        is_pdf = path.suffix.lower() == ".pdf"
        preview = path if is_pdf else reading_pdfs / (ident + ".pdf")
        entry = dict(id=ident, title=path.stem.replace("+", " · "),
                     group="课件 / "+("课程资料" if "数据结构与算法（C语言版）" in path.parts else "竞赛与集训"),
                     format=path.suffix[1:].upper(), source=original(path), search=path.stem)
        if preview.is_file():
            entry.update(kind="courseware", pdf=package_pdf(preview, ident),
                         description="PDF 课件 · 在线阅读" if is_pdf else "PDF 阅读版")
        else:
            entry.update(kind="resource", description="原始资料 · 下载后使用对应软件打开")
            entry["full"] = entry["summary"] = '<div class="resource-card"><span>'+entry["format"]+'</span><h2>'+escape(entry["title"])+\
                '</h2><p>这份资料保留原始格式。打开原文件页面后，可下载到本地阅读。</p><a class="primary" href="'+entry["source"]+'" target="_blank" rel="noopener">查看与下载原文件 ↗</a></div>'
        pages.append(entry)

    for page in pages:
        if "text" in page:
            page["search"] = page.pop("text")
            page["full"] = page["summary"] = render(page["search"], page["id"], page.pop("path"))

    template = read_template(PAGE_ROOT / "algorithms/index.html")
    payload = json.dumps(pages, ensure_ascii=False).replace("</", r"<\/")
    template = template.replace("<!--CHAPTER_DATA-->", payload)
    folder_data = json.dumps(list(competition_folders.values()), ensure_ascii=False).replace("</", r"<\/")
    template = template.replace("<!--COMPETITION_DATA-->", folder_data)
    template = template.replace("<!--SOURCE_URL-->", f"{github}/tree/{quote(branch, safe='')}/{quote('算法')}")
    resource_count = len(course_pages) + len(seen)
    template = template.replace("<!--RESOURCE_COUNT-->", str(resource_count))
    (destination / "index.html").write_text(template, encoding="utf-8", newline="\n")
    shutil.copyfile(PAGE_ROOT / "algorithms/algorithms-hero.webp", destination / "algorithms-hero.webp")
    copy_mathjax(destination)
    print(f"Packaged algorithms: {len(pages)} sections, {len(course_pages)} chapter PDFs, "
          f"{len(topics)} topics, 8 question lists, {len(seen)} supplemental resources.")


def build_linux(output, github, branch):
    """Read the Linux notes in their existing folders; keep Bash dollars literal."""
    root = REPO / OPERATING_SYSTEMS_BOARD / "Linux"
    source = PAGE_ROOT / "linux"
    destination = output / "linux"
    destination.mkdir(parents=True, exist_ok=True)
    pages, routes, heading_routes = [], {}, {}
    summary_parts = re.split(r"(?m)^## \[([a-z0-9-]+)\] [^\n]*\n", (source / "精要速查.md").read_text(encoding="utf-8"))
    summaries = {summary_parts[index]: summary_parts[index+1].strip() for index in range(1, len(summary_parts), 2)}
    known = {
        "核心知识/Linux命令大全.md": "commands", "核心知识/知识图谱.html": "command-map",
        "Shell.md": "shell", "补充理解/补充理解.md": "sticky-bit",
        "补充理解/Linux优越性.md": "linux-benefits",
        "补充理解/WSL 终端文件下载与安装使用笔记.md": "wsl-downloads",
        "补充理解/curl命令图解.md": "curl",
        "习题/命令习题1.md": "practice-1", "习题/命令习题2.md": "practice-2",
    }
    groups = [("核心知识", "core", root / "核心知识"),
              ("Shell.md", "shell", root / "Shell.md"),
              ("补充理解", "supplement", root / "补充理解"),
              ("习题", "practice", root / "习题")]
    descriptions = {
        "commands": "文件、权限、网络与进程，从常用命令建立基础。",
        "command-map": "按分类检索命令、参数和示例，交互式速查。",
        "shell": "变量、条件、循环与函数，把重复操作写成脚本。",
        "sticky-bit": "目录权限、删除规则与粘滞位的补充理解。",
        "linux-benefits": "理解开源、资源管理与 Linux 的适用场景。",
        "wsl-downloads": "在 WSL 中下载、解压与安装 Linux 软件。",
        "curl": "请求控制、接口调试、认证与文件下载。",
        "practice-1": "用户、用户组与文件权限；先作答，再核对答案。",
        "practice-2": "常用命令、进程与系统管理；检验理解，回查笔记。",
    }

    def original(path):
        return f"{github}/blob/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}"

    for group, category, folder in groups:
        files = [folder] if folder.is_file() else list(folder.rglob("*"))
        files = [path for path in files if path.is_file() and path.suffix in (".md", ".html") and path.name != "README.md"]
        files.sort(key=lambda path: (list(known).index(path.relative_to(root).as_posix())
                                    if path.relative_to(root).as_posix() in known else len(known), path.as_posix()))
        for path in files:
            relative = path.relative_to(root).as_posix()
            # The command map is now the quick mode of the command notes.
            # Keep the original HTML in the notes tree without a duplicate web entry.
            if relative == "核心知识/知识图谱.html":
                continue
            ident = known.get(relative, "note-"+hashlib.sha256(relative.encode()).hexdigest()[:10])
            pages.append(dict(id=ident, title=path.stem, group=group, category=category,
                              kind="diagram" if path.suffix == ".html" else "practice" if category == "practice" else "note",
                              path=path, relative=relative, source=original(path),
                              description=descriptions.get(ident, "沿原有目录阅读笔记，连接概念与实践。")))
            routes[path.resolve()] = ident

    def slug(title):
        return re.sub(r"[^\w\-\s]", "", title.lower()).replace(" ", "-")

    def command_cards(text, anchors):
        """Derive compact cards from the same Markdown used for the full article."""
        tokens = MarkdownIt("commonmark").enable("table").parse(text)
        starts, group = [], "常用命令"
        for index, token in enumerate(tokens):
            if token.type == "heading_open" and token.tag == "h1":
                group = tokens[index+1].content.replace("**", "")
            if token.type == "heading_open" and token.tag == "h2":
                starts.append((index, group))

        def plain(value):
            value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
            return value.replace("**", "").replace("`", "").replace("==", "").strip()

        cards = []
        for position, (start, group) in enumerate(starts):
            end = starts[position+1][0] if position+1 < len(starts) else len(tokens)
            # Do not include the next category's introduction in this command.
            end = next((i for i in range(start+1, end) if tokens[i].type == "heading_open" and tokens[i].tag == "h1"), end)
            chunk = tokens[start:end]
            title = tokens[start+1].content
            name = re.sub(r"^\d+(?:\.\d+)*(?:[.、]\s*|\s+)", "", plain(title))
            description = next((plain(chunk[i+1].content) for i, token in enumerate(chunk[:-1])
                                if token.type == "paragraph_open" and chunk[i+1].type == "inline"), "查看常用语法与完整用法。")
            usage, parameters = "", []
            for index, token in enumerate(chunk[:-1]):
                if token.type == "heading_open" and "语法" in chunk[index+1].content:
                    stop = next((i for i in range(index+3, len(chunk)) if chunk[i].type == "heading_open"), len(chunk))
                    for candidate_index in range(index+3, stop):
                        candidate = chunk[candidate_index]
                        codes = [child.content for child in (candidate.children or []) if child.type == "code_inline"]
                        if codes:
                            usage = " ".join(codes) if chunk[candidate_index-1].type == "td_open" else codes[0]
                            break
                        if candidate.type == "fence":
                            usage = next((line.strip() for line in candidate.content.splitlines() if line.strip() and not line.lstrip().startswith("#")), "")
                            break
                    if usage:
                        break
            if not usage:
                command = re.split(r"[/\s与]", name)[0]
                usage = next((line.strip() for token in chunk if token.type == "fence"
                              for line in token.content.splitlines()
                              if re.match(r"^"+re.escape(command)+r"(?:\s|$)", line.strip())), "")
            usage = re.split(r"\s+(?:#|//)\s", usage, maxsplit=1)[0]
            for index, token in enumerate(chunk):
                if token.type != "tr_open":
                    continue
                stop = next((i for i in range(index+1, len(chunk)) if chunk[i].type == "tr_close"), len(chunk))
                cells = [plain(t.content) for t in chunk[index:stop] if t.type == "inline"]
                if len(cells) >= 2 and re.match(r"^-[a-zA-Z-]", cells[0]):
                    parameters.append(dict(option=cells[0], description=cells[1]))
                if len(parameters) == 4:
                    break
            if len(parameters) < 4:
                for token in chunk:
                    if token.type != "inline":
                        continue
                    option = re.match(r"^(-{1,2}[A-Za-z][A-Za-z-]*)(?:\s|[:：])\s*(.*)", plain(token.content))
                    if option and option[1] not in [item["option"] for item in parameters]:
                        parameters.append(dict(option=option[1], description=option[2]))
                    if len(parameters) == 4:
                        break
            cards.append(dict(name=name, group=plain(group), description=description,
                              usage=usage, parameters=parameters, anchor=anchors[slug(title)]))
        return cards

    for page in pages:
        path, ident = page["path"], page["id"]
        if page["kind"] == "diagram":
            resource = destination / "resources" / (ident+".html")
            resource.parent.mkdir(exist_ok=True)
            shutil.copyfile(path, resource)
            page["embed"] = "resources/"+resource.name
            page["full"] = ""
            page["search"] = page["title"]+" "+" ".join(re.findall(r'(?:name|desc|tip):\s*"([^"\n]*)"', path.read_text(encoding="utf-8")))
            continue

        text = path.read_text(encoding="utf-8-sig")
        text = re.sub(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n", "", text)
        page["search"] = text
        md = MarkdownIt("commonmark", {"html": True}).enable("table")
        anchors = heading_routes[ident] = {}
        state = {"heading": 0, "mode": "full"}

        def heading(tokens, index, options, env):
            state["heading"] += 1
            anchor = ident+("-quick" if state["mode"] == "summary" else "")+"-h"+str(state["heading"])
            title = tokens[index+1].content
            tokens[index].attrSet("id", anchor)
            if state["mode"] == "full":
                anchors.setdefault(slug(title), anchor)
            return md.renderer.renderToken(tokens, index, options, env)

        def fence(tokens, index, options, env):
            token = tokens[index]
            language = token.info.strip().split()[0] if token.info.strip() else "text"
            return ('<figure class="code-block"><figcaption><span>'+escape(language.upper())+
                    '</span><button class="copy-code" type="button" aria-label="复制代码">复制代码</button></figcaption>'+
                    '<pre><code class="language-'+escape(language, quote=True)+'">'+escape(token.content)+
                    '</code></pre></figure>\n')

        md.renderer.rules["heading_open"] = heading
        md.renderer.rules["fence"] = fence

        def render(body):
            markup = md.render(body)
            markup = re.sub(r"(<pre\b[\s\S]*?</pre>)|==([^\n]+?)==",
                            lambda m: m[1] if m[1] else "<mark>"+m[2]+"</mark>", markup)
            markup = re.sub(r"<table>([\s\S]*?)</table>", r'<div class="table-scroll"><table>\1</table></div>', markup)
            return render_callout_labels(markup)

        if page["kind"] == "practice":
            match = re.search(r"(?m)^## (?:[一二三四五六七八九十]+[、.]\s*)?参考答案[^\n]*\n", text)
            if match:
                answers = text[match.end():]
                appendix = re.search(r"(?m)^# ==笔记==\s*$", answers)
                tail = answers[appendix.start():] if appendix else ""
                answers = answers[:appendix.start()] if appendix else answers
                page["full"] = render(text[:match.start()])+('<details class="answers"><summary>展开参考答案与解析</summary>'+
                                       render(answers)+'</details>')+render(tail)
            else:
                page["full"] = render(text)
        else:
            page["full"] = render(text)
        if ident == "commands":
            page["commands"] = command_cards(text, anchors)
        if ident in summaries:
            state.update(heading=0, mode="summary")
            page["summary"] = render(summaries[ident])
            page["search"] += "\n"+summaries[ident]

    for page in pages:
        path, ident = page.pop("path"), page["id"]

        def local_link(match):
            url = match["url"]
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                return match[0]
            if not parts.path and parts.fragment in routes.values():
                return match[0]
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path.resolve()
            target_id = routes.get(target)
            if target_id:
                fragment = unquote(parts.fragment)
                url = "#"+heading_routes.get(target_id, {}).get(fragment, target_id)
            elif parts.path:
                if not target.is_relative_to(REPO) or not target.exists():
                    raise FileNotFoundError(f"Linux note link is missing: {path}: {url}")
                kind = "tree" if target.is_dir() else "blob"
                url = f"{github}/{kind}/{quote(branch, safe='')}/{quote(target.relative_to(REPO).as_posix())}"
                if parts.fragment:
                    url += "#"+parts.fragment
            return match["prefix"]+match["q"]+url+match["q"]

        page["full"] = HREF.sub(local_link, page["full"])
        if page.get("summary"):
            page["summary"] = HREF.sub(local_link, page["summary"])
    payload = json.dumps(pages, ensure_ascii=False).replace("</", r"<\/")
    template = read_template(source / "index.html")
    values = {"CHAPTER_DATA": payload,
              "SOURCE_URL": f"{github}/tree/{quote(branch, safe='')}/{quote(root.relative_to(REPO).as_posix())}",
              "NOTE_COUNT": str(sum(page["kind"] != "diagram" for page in pages)),
              "COMMAND_COUNT": str(sum(len(page.get("commands", [])) for page in pages))}
    for key, value in values.items():
        template = template.replace("<!--"+key+"-->", value)
    (destination / "index.html").write_text(template, encoding="utf-8", newline="\n")
    shutil.copyfile(source / "linux-hero.webp", destination / "linux-hero.webp")
    print(f"Packaged Linux: {len(pages)} entries, original directory groups, notes and interactive diagrams.")


def programming_languages():
    """Discover languages without making the website depend on a fixed list."""
    known = {
        "C与C++": ("c-cpp", "C / C++", "C & C++", "从内存与类型出发，把基础写扎实。", "c-cpp-hero.webp"),
        "JAVA": ("java", "Java", "JAVA", "从对象到应用，连接语法、框架与实践。", "java-hero.webp"),
        "Python": ("python", "Python", "PYTHON", "用清晰的表达，把想法变成可运行的代码。", "python-hero.webp"),
    }
    folders = [p for p in (REPO / "编程语言").iterdir() if p.is_dir() and not p.name.startswith('.')]
    folders.sort(key=lambda p: (list(known).index(p.name) if p.name in known else len(known), p.name.casefold()))
    languages = []
    for folder in folders:
        default_slug = "language-" + hashlib.sha256(folder.name.encode()).hexdigest()[:10]
        slug, title, label, description, cover = known.get(folder.name, (
            default_slug, folder.name, folder.name.upper(), "沿着语法、例题与实践，逐步理解这门语言。", "programming-hero.webp"))
        languages.append(dict(slug=slug, title=title, label=label, description=description, cover=cover, folder=folder))
    return languages


def build_programming(output, github, branch):
    return build_readers(output, github, branch, programming_languages(), PAGE_ROOT / "programming",
                         output / "programming-languages")


def build_cloud_native(output, github, branch):
    readers = [dict(slug="cloud-native", title="云原生", label="CLOUD NATIVE",
                    description="从容器与服务出发，在部署、排障与项目中连接知识。",
                    cover="cloud-native-hero.webp", folder=REPO / "云原生",
                    section_covers={
                        "Docker": "section-docker.webp", "DevOps": "section-devops.webp",
                        "数据库与中间件": "section-database-middleware.webp",
                        "运维与服务部署": "section-operations-deployment.webp",
                        "Kubernetes": "section-kubernetes.webp", "可观测性": "section-observability.webp",
                        "微服务": "section-microservices.webp", "云计算基础": "section-cloud-computing.webp"},
                    topic_covers={"数据库与中间件": {
                        "MySQL": "topic-mysql.webp", "Nginx": "topic-nginx.webp",
                        "EMQX": "topic-emqx.webp", "MinIO": "topic-minio.webp", "SRS": "topic-srs.webp"}},
                    topic_intros={("运维与服务部署", "换热站项目"): "运维与服务部署/换热站项目/README.md"})]
    return build_readers(output, github, branch, readers, PAGE_ROOT / "cloud-native", output,
                         profile="cloud-native")[0]


def build_learning_plans(output, github, branch):
    readers = [dict(slug="learning-plans", title="学习计划", label="LEARNING PLANS",
                    description="明确当前的方向，把长期目标落到一次次学习、实践与复盘。",
                    cover="learning-plans-hero.webp", folder=REPO / "学习计划")]
    return build_readers(output, github, branch, readers, PAGE_ROOT / "learning-plans", output,
                         profile="learning-plans")[0]


def build_frontend(output, github, branch):
    readers = [dict(slug="front-end", title="前端基础", label="FRONTEND",
                    description="从页面结构到交互组件，在语法、示例与项目中理解前端。",
                    cover="frontend-hero.webp", folder=REPO / "前端基础",
                    section_covers={"标记语言": "section-markup.webp",
                                    "JavaScript": "section-javascript.webp",
                                    "Vue": "section-vue.webp"})]
    return build_readers(output, github, branch, readers, PAGE_ROOT / "front-end", output,
                         profile="front-end")[0]


def build_ai(output, github, branch):
    readers = [dict(slug="ai", title="AI", label="ARTIFICIAL INTELLIGENCE",
                    description="从模型原理到应用开发，在笔记、代码与复盘中理解人工智能。",
                    cover="ai-hero-v2.webp", folder=REPO / "AI")]
    return build_readers(output, github, branch, readers, PAGE_ROOT / "ai", output,
                         profile="ai")[0]


def build_subject_readers(output, github, branch):
    """Publish notes and course materials at their existing subject addresses."""
    engineering = REPO / ENGINEERING_BOARD
    engineering_parent = (ENGINEERING_BOARD, "../software-engineering/")
    subjects = [
        dict(slug="computer-organization", title="计算机组成原理", label="COMPUTER ORGANIZATION",
             folder=engineering / "计算机组成原理", cover="computer-organization-hero-v3.webp",
             description="从数字逻辑、组合与时序电路，到运算器和存储系统。",
             hero_lines=["从数字逻辑，", "到计算机系统。"], parent=engineering_parent,
             section_order=["笔记", "课件资源", "习题"], math=True),
        dict(slug="computer-networking", title="计算机网络", label="COMPUTER NETWORKING",
             folder=engineering / "计算机网络", cover="computer-networking-hero.webp",
             description="沿着协议、报文与路由阅读网络笔记和实验。",
             hero_lines=["从网络协议，", "到报文传递。"], parent=engineering_parent,
             section_order=["笔记", "课件", "实验"], math=True),
        dict(slug="software-testing", title="软件测试", label="SOFTWARE TESTING",
             folder=engineering / "软件测试", cover="software-testing-hero.webp",
             description="从用例设计到集成测试，核对预期与实际结果。",
             hero_lines=["从设计用例，", "到验证结果。"], parent=engineering_parent,
             section_order=["知识笔记", "软件测试实践记录"]),
        dict(slug="software-requirements", title="软件需求与分析", label="SOFTWARE REQUIREMENTS",
             folder=engineering / "软件需求与分析", cover="software-requirements-hero.webp",
             description="从需求确定与可视化建模，到软件分析、设计和质量管理。",
             hero_lines=["从确定需求，", "到分析与设计。"], parent=engineering_parent,
             section_order=["复习", "课件", "软需"],
             section_titles={"复习": "阅读与复习", "课件": "新版课件", "软需": "旧版资料"},
             section_descriptions={"复习": "按主题复习，查阅课件、章节笔记和测验勘误。",
                                   "软需": "查阅旧版章节笔记、讲义原图和测验。"}),
        dict(slug="general-studies", title="通识与拓展", label="GENERAL STUDIES",
             folder=REPO / "通识与拓展", cover="general-studies-hero-v2.webp",
             description="阅读金融、法律、思维与英语学习笔记。",
             hero_lines=["通识与拓展，", "从问题出发。"], section_order=["金融", "法律", "思维", "英语"],
             section_covers={"金融": "section-finance.webp", "法律": "section-law.webp",
                             "思维": "section-thinking.webp", "英语": "section-english.webp"},
             section_descriptions={
                 "金融": "梳理金融基础、资产配置与投资决策复盘。",
                 "法律": "查阅合同、劳动关系、公司法与个人信息保护等主题。",
                 "思维": "练习界定问题、分析原因与检验解决方案。",
                 "英语": "按词汇、听说、阅读写作和技术英语组织学习笔记。",
             }),
        dict(slug="probability-statistics", title="概率论与数理统计", label="PROBABILITY & STATISTICS",
             folder=REPO / "数学/概率论与数理统计", cover="probability-statistics-hero-v2.webp",
             description="从随机事件和概率分布，到抽样、估计与检验。",
             hero_lines=["理解随机，", "用数据作出判断。"], parent=("数学", "../math/"),
             section_order=["基础概念", "习题"], math=True),
        dict(slug="powershell", title="PowerShell", label="POWERSHELL",
             folder=REPO / OPERATING_SYSTEMS_BOARD / "PowerShell", cover="powershell-hero.webp",
             description="查阅常用命令、对象管道、脚本语法和 Windows 开发环境排查方法。",
             hero_lines=["PowerShell 命令", "与对象管道"],
             parent=(OPERATING_SYSTEMS_BOARD, "../operating-systems/"),
             section_order=["核心知识", "补充理解"],
             section_descriptions={"核心知识": "查阅常用命令，理解对象管道和脚本语法。",
                                   "补充理解": "理解 Windows 开发环境，定位常见配置和运行故障。"}),
        dict(slug="product-business", title=PRODUCT_BUSINESS_BOARD, label="PRODUCT & BUSINESS THINKING",
             folder=REPO / PRODUCT_BUSINESS_BOARD, cover="product-business-hero-v4.webp",
             description="从日常观察出发，探索产品设计、商业逻辑与企业发展。",
             hero_lines=[PRODUCT_BUSINESS_BOARD], section_order=["产品分析", "商业模式分析", "现象分析"],
             section_descriptions={"产品分析": "用户与产品", "商业模式分析": "价值与收益", "现象分析": "企业与市场"},
             article_covers={
                 "产品的适用边界与用户使用成本": "学习成本与累计收益.svg",
                 "用户体验与企业商业目标之间的冲突": "用户与企业目标冲突.svg",
                 "软件功能的冰山模型与简洁性设计": "功能冰山模型.svg",
                 "Personal Agent 的商业化悖论与宏观约束": "Personal Agent 的商业化悖论与宏观约束_封面.svg",
                 "高频业务引流与企业多业务协同": "高频业务与多业务协同总览.svg",
                 "为什么微信能够脱颖而出并形成竞争壁垒": "微信成功机制总览.svg",
                 "为什么成功的企业反而难以适应技术变革": "最后的晚餐与未来的盛宴.svg",
                 "为什么校内二手交易平台难以成功": "显示器供需错位.svg",
                 "企业权力结构与发展阶段的适应性分析": "权力结构动态博弈.svg",
                 "企业管理层级与组织扁平化的适用边界": "管理层级与权力分配.svg",
                 "竞争压力与企业竞争力之间的关系": "竞争压力的两种结果.svg",
             },
             homepage_covers={
                 "Personal Agent 的商业化悖论与宏观约束": "Personal Agent 的商业化悖论与宏观约束_封面.svg",
                 "为什么校内二手交易平台难以成功": "校内二手交易平台可行性总览.svg",
                 "企业权力结构与发展阶段的适应性分析": "企业发展阶段与权力结构总览.svg",
             },
             article_collection=True, math=True),
    ]
    published = set()
    for subject in subjects:
        if subject["folder"].is_dir():
            slug = subject["slug"]
            build_readers(output, github, branch, [subject], PAGE_ROOT / slug, output, profile="subject")
            published.add(slug)
    return published


def build_readers(output, github, branch, languages, source, destination, *, profile="programming"):
    """Generate readers from source notes; keep templates and all outputs in docs."""
    destination.mkdir(parents=True, exist_ok=True)
    cloud = profile == "cloud-native"
    plans = profile == "learning-plans"
    frontend = profile == "front-end"
    ai = profile == "ai"
    subject = profile == "subject"
    standalone = cloud or plans or frontend or ai or subject
    resource_root = destination / languages[0]["slug"] if standalone else destination
    shutil.copytree(source / "阅读资源", resource_root / "阅读资源", dirs_exist_ok=True)
    routes, headings = {}, {}
    aliases = {}
    supported = {".md", ".html", ".pdf", ".ppt", ".pptx", ".doc", ".docx", ".zip"}
    if ai:
        supported.add(".py")
    group_order = ["Java基础语法", "Python基础语法", "MyBatis", "Spring", "Python后端", "环境与依赖管理", "补充理解", "实战日志", "习题", "课件"]
    if cloud:
        group_order = ["Docker", "DevOps", "数据库与中间件", "运维与服务部署", "Kubernetes", "可观测性", "微服务"]
    elif plans:
        group_order = ["进行中", "阶段性完成", "已结束或舍弃", "学习方法"]
    elif frontend:
        group_order = ["标记语言", "JavaScript", "Vue"]
    elif ai:
        group_order = ["基础知识", "Agent", "AI实践记录", "提示词模板", "错题与易错点"]
    elif subject:
        group_order = languages[0]["section_order"]
    group_names = {name.casefold(): index for index, name in enumerate(group_order)}

    def original(path):
        kind = "tree" if path.is_dir() else "blob"
        return f"{github}/{kind}/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}"

    def plain(value):
        return re.sub(r"==|[*`#]", "", value).strip()

    def slug_heading(value):
        return re.sub(r"[^\w\-\s]", "", plain(value).lower()).replace(" ", "-")

    def ai_section(path):
        return path.parts[0] if len(path.parts) > 1 else "错题与易错点" if "错题" in path.stem else "其他笔记"

    def subject_order(name):
        match = re.match(r"^第([一二三四五六七八九十])章|^(\d+)", name)
        if match:
            number = int(match[2]) if match[2] else "一二三四五六七八九十".index(match[1]) + 1
            return (1, number, name)
        return (0 if name in ("README", "阅读指南") else 2, 0, name)

    for language in languages:
        folder = language["folder"]
        entries = language["entries"] = []
        intro_paths = {folder / name for name in language.get("topic_intros", {}).values()}
        files = [p for p in folder.rglob("*") if p.is_file() and (p.suffix.lower() in supported or plans and not p.suffix)
                 and p not in intro_paths
                 and not p.name.startswith("~$")
                 and not any(part.startswith('.') for part in p.relative_to(folder).parts)
                 and not (ai and p.suffix.lower() == ".py" and (p.stem.startswith("test_") or p.name == "conftest.py"))]
        if language.get("article_collection"):
            files = [p for p in files if p.suffix.lower() == ".md" and len(p.relative_to(folder).parts) > 1
                     and p.relative_to(folder).parts[0] in group_order]
        if cloud:
            # Keep one entry for identical deployment manuals, preferring project records.
            fingerprints = {}
            unique = []
            for path in sorted(files, key=lambda p: ("运维与服务部署" not in p.parts, p.as_posix().casefold())):
                text = path.read_text(encoding="utf-8-sig") if path.suffix.lower() == ".md" else ""
                fingerprint = hashlib.sha256(text.encode()).hexdigest() if text.strip() else None
                if fingerprint and fingerprint in fingerprints:
                    aliases[path.resolve()] = fingerprints[fingerprint]
                else:
                    if fingerprint:
                        fingerprints[fingerprint] = path.resolve()
                    unique.append(path)
            files = unique

        def order(path):
            relative = path.relative_to(folder)
            top = relative.parts[0] if len(relative.parts) > 1 else "学习方法" if plans else path.stem if cloud else ""
            if ai:
                top = ai_section(relative)
            if subject:
                return (group_names.get(top.casefold(), len(group_order)),
                        tuple(subject_order(part) for part in (*relative.parts[1:-1], path.stem)))
            suborder = {"核心语法": 0, "知识笔记": 0, "Spring Core": 0, "Spring MVC": 1,
                        "Spring Boot": 2, "补充理解": 1, "习题": 2, "期末复习": 3}
            parents = tuple((suborder.get(part, 4), part.casefold()) for part in relative.parts[1:-1])
            if plans:
                priorities = ["后端 × AI 应用 × 云原生：两年成长路线", "Java后端工程能力提升计划-2026-10",
                              "Java后端分阶段学习计划", "后端小项目", "AI学习计划书", "Python 学习与能力补齐计划", "Docker学习计划"]
                tracks = tuple(({"主线": 0, "副线": 1}.get(part, 2), part.casefold())
                               for part in relative.parts[1:-1])
                return (group_names.get(top.casefold(), len(group_order)),
                        tracks,
                        priorities.index(path.stem) if path.stem in priorities else len(priorities), relative.as_posix().casefold())
            return (group_names.get(top.casefold(), len(group_order)),
                    parents, path.suffix.lower() != ".md", path.stem not in ("面向对象程序设计", "核心语法"), relative.as_posix().casefold())

        for path in sorted(files, key=order):
            relative = path.relative_to(folder).as_posix()
            ident = "note-" + hashlib.sha256(relative.casefold().encode()).hexdigest()[:12]
            kind = {".md": "note", ".html": "diagram", ".pdf": "pdf"}.get(path.suffix.lower(), "resource")
            if plans and not path.suffix:
                kind = "note"
            if ai and path.suffix.lower() == ".py":
                kind = "note"
            if kind == "note" and not plans and not ai and any(word in relative for word in ("习题", "练习", "题目")):
                kind = "practice"
            entry = dict(id=ident, title=path.stem, group=path.parent.relative_to(folder).as_posix(),
                         kind=kind, format=path.suffix[1:].upper() or "MD", source=original(path), relative=relative,
                         path=path, headings=[], full="", search="", pending=False)
            parents = path.parent.relative_to(folder).parts
            entry["section"] = parents[0] if parents else "学习方法" if plans else path.stem if cloud else ""
            entry["subgroup"] = " / ".join(parents[1:]) or "板块笔记"
            entry["group"] = "基础笔记" if entry["group"] == "." else entry["group"].replace("/", " / ")
            if plans and not parents:
                entry["group"] = "学习方法"
            if ai:
                entry["section"] = ai_section(path.relative_to(folder))
                if not parents:
                    entry["group"] = entry["section"]
                if path.suffix.lower() == ".py":
                    entry["title"] = path.name
                    entry["sourceLabel"] = "查看 Python 源码 ↗"
            if subject and relative.endswith("/README.md"):
                entry["title"] = "阅读指南"
            entries.append(entry)
            routes[path.resolve()] = (language["slug"], ident)

        for old, new in READER_PATH_MOVES.get(language["slug"], {}).items():
            old_path, new_path = (folder / old).resolve(), (folder / new).resolve()
            if not old_path.exists() and new_path in routes:
                aliases[old_path] = new_path

    for alias, target in aliases.items():
        routes[alias] = routes[target]

    for language in languages:
        target_folder = destination / language["slug"]
        target_folder.mkdir(parents=True, exist_ok=True)
        reader_math = ai or language.get("math", False)
        if frontend or reader_math:
            copy_mathjax(target_folder)
        reader_mermaid = ai or language["slug"] == "computer-organization"
        if reader_mermaid:
            shutil.copyfile(PAGE_ROOT / "vendor/mermaid-11.12.1.min.js", target_folder / "阅读资源/mermaid.min.js")
            shutil.copyfile(PAGE_ROOT / "vendor/LICENSE-mermaid", target_folder / "阅读资源/LICENSE-mermaid")
        language["notes"] = 0
        language["resources"] = 0
        for page in language["entries"]:
            path, ident = page["path"], page["id"]
            if page["kind"] not in ("note", "practice"):
                language["resources"] += 1
                page["search"] = page["title"] + " " + page["group"]
                if path.suffix.lower() in (".ppt", ".pptx", ".doc", ".docx"):
                    digest = reading_digest(path)[:12]
                    preview = source / "reading-pdfs" / (digest + ".pdf")
                    if preview.is_file():
                        path = preview
                        page["kind"] = "pdf"
                if plans and page["kind"] == "diagram":
                    content = re.sub(r'<(script|style)\b[^>]*>[\s\S]*?</\1>', '', path.read_text(encoding="utf-8-sig"), flags=re.I)
                    page["search"] += " " + html.unescape(re.sub(r'<[^>]+>', ' ', content))
                resource_field = {"diagram": "embed", "pdf": "pdf"}.get(page["kind"])
                if path.suffix.lower() == ".zip" and path.stat().st_size < 5 * 1024 * 1024:
                    resource_field = "download"
                if resource_field:
                    name = ident + path.suffix.lower()
                    resource = target_folder / "resources" / name
                    resource.parent.mkdir(exist_ok=True)
                    shutil.copyfile(path, resource)
                    page[resource_field] = "resources/" + name
                continue
            text = path.read_text(encoding="utf-8-sig")
            is_code = ai and path.suffix.lower() == ".py"
            if not is_code:
                text = re.sub(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n", "", text)
            page["pending"] = not bool(text.strip())
            language["notes"] += not page["pending"]
            page["search"] = text
            if language.get("article_collection"):
                status = re.search(r"^>\s*(?:研究)?状态[：:]\s*(.+)$", text, re.M)
                if status:
                    page["status"] = status[1].strip()
            md = MarkdownIt("commonmark", {"html": True}).enable("table")
            latex = frontend and path.stem.casefold() == "latex"
            if reader_math or latex:
                enable_reader_math(md)
            if ai or frontend:
                md.enable("strikethrough")
            if plans:
                tasks = []

                def task_item(tokens, index, options, env):
                    token = tokens[index]
                    if index + 2 < len(tokens) and tokens[index+1].type == "paragraph_open" and tokens[index+2].type == "inline":
                        children = tokens[index+2].children or []
                        if children and children[0].type == "text":
                            task = re.match(r'^\[([ xX])\]\s+', children[0].content)
                            if task:
                                checked = task[1].lower() == "x"
                                tasks.append(checked)
                                token.attrJoin("class", "task-item")
                                children[0].content = children[0].content[task.end():]
                                checkbox = Token("html_inline", "", 0)
                                checkbox.content = '<input type="checkbox" disabled' + (' checked' if checked else '') + ' aria-label="原计划' + ('已勾选' if checked else '未勾选') + '"> '
                                children.insert(0, checkbox)
                    return md.renderer.renderToken(tokens, index, options, env)

                md.renderer.rules["list_item_open"] = task_item
            anchors = headings[path.resolve()] = {}
            duplicate_slugs = {}

            def heading(tokens, index, options, env):
                title = tokens[index+1].content
                anchor = ident + "-h" + str(len(page["headings"]) + 1)
                tokens[index].attrSet("id", anchor)
                stem = slug_heading(title)
                number = duplicate_slugs.get(stem, 0)
                duplicate_slugs[stem] = number + 1
                anchors[stem + ("-" + str(number) if number else "")] = anchor
                page["headings"].append(dict(id=anchor, title=plain(title), level=int(tokens[index].tag[1])))
                return md.renderer.renderToken(tokens, index, options, env)

            def fence(tokens, index, options, env):
                token = tokens[index]
                code_language = token.info.strip().split()[0].lower() if token.info.strip() else "text"
                code = ('<figure class="code-block"><figcaption><span>' + escape(code_language.upper()) +
                        '</span><button class="copy-code" type="button" aria-label="复制代码">复制代码</button></figcaption>' +
                        '<pre><code class="language-' + escape(code_language, quote=True) + '">' +
                        escape(token.content) + '</code></pre></figure>\n')
                if reader_mermaid and code_language == "mermaid":
                    page["diagrams"] = True
                    return '<section class="diagram-block"><div class="mermaid-diagram" role="img" aria-label="知识流程图"></div><details><summary>查看流程图源码</summary>' + code + '</details></section>\n'
                return code

            md.renderer.rules["heading_open"] = heading
            md.renderer.rules["fence"] = fence
            if is_code:
                token = Token("fence", "code", 0)
                token.info, token.content = "python", text
                markup = fence([token], 0, {}, {})
            else:
                markup = md.render(text)
            if reader_math or latex:
                page["math"] = bool(re.search(r'class="math-(?:inline|display)"', markup))
            if ai:
                page["chapters"] = []
                for item in page["headings"]:
                    if page["section"] != "提示词模板" and item["level"] == 1 and re.match(r"^第.+篇[：:]", item["title"]):
                        page["chapters"].append(dict(id=item["id"], title=item["title"], headings=[]))
                    elif item["level"] == 2 and page["chapters"]:
                        page["chapters"][-1]["headings"].append(dict(id=item["id"], title=item["title"]))
            if plans:
                page["tasks"] = dict(done=sum(tasks), total=len(tasks))
            markup = re.sub(r"(<figure class=\"code-block\">[\s\S]*?</figure>)|(<code\b[^>]*>[\s\S]*?</code>)|==([^\n]+?)==",
                            lambda m: m[1] or m[2] or "<mark>" + m[3] + "</mark>", markup)
            markup = re.sub(r"<table>([\s\S]*?)</table>", r'<div class="table-scroll"><table>\1</table></div>', markup)
            markup = render_callout_labels(markup)
            if page["kind"] == "practice" and "<details" not in markup:
                answer = re.search(r'<h([1-6])\b[^>]*>[^<]*(?:<[^>]+>)*\s*参考答案', markup)
                if answer:
                    markup = markup[:answer.start()] + '<details class="answers"><summary>展开参考答案与解析</summary>' + markup[answer.start():] + '</details>'
            page["full"] = markup

    if cloud or frontend:
        for language in languages:
            for page in language["entries"]:
                original_section = page["section"]
                page["originalSection"] = original_section
                parts = page["relative"].split("/")
                page["topic"] = ""
                if page["pending"]:
                    page["topic"] = "待学"
                    page["subgroup"] = "待学主题"
                elif cloud and original_section in ("数据库与中间件", "运维与服务部署") and len(parts) > 1:
                    page["topic"] = parts[1] if len(parts) > 2 else page["title"]
                    subgroup = " / ".join(parts[2:-1]) or "基础笔记"
                    page["subgroup"] = {
                        "MinIO-Java / md": "Java 集成", "基础知识 / 小窍门": "补充理解",
                        "基础知识 / 系统操作手册": "系统操作手册", "操作踩坑手册": "排错与易错点",
                    }.get(subgroup, subgroup)

    def copy_asset(path, target_folder):
        name = hashlib.sha256(path.relative_to(REPO).as_posix().encode()).hexdigest()[:12] + path.suffix.lower()
        asset = target_folder / "assets" / name
        asset.parent.mkdir(exist_ok=True)
        shutil.copyfile(path, asset)
        return "assets/" + name

    attributes = re.compile(r'(?P<prefix>\b(?P<attribute>href|src)\s*=\s*)(?P<q>["\'])(?P<url>[^"\']*)(?P=q)')
    for language in languages:
        target_folder = destination / language["slug"]
        article_collection = language.get("article_collection")
        article_covers = language.get("article_covers", {})
        homepage_covers = language.get("homepage_covers", {})

        def rewrite_links(markup, path, page=None):
            def rewrite(match):
                url = html.unescape(match["url"])
                parts = urlsplit(url)
                if parts.scheme or parts.netloc or url.startswith(("//", "data:")):
                    return match[0]
                target = (path.parent / unquote(parts.path).replace("\\", "/")).resolve() if parts.path else path.resolve()
                if not target.is_relative_to(REPO):
                    return match[0]
                if not target.exists() and parts.path:
                    # Notes sometimes retain a link after the target moves to a subfolder.
                    candidates = [p for p in routes if p.name == target.name and p.is_relative_to(language["folder"])]
                    if len(candidates) == 1:
                        target = candidates[0]
                route = routes.get(target)
                if route and target.suffix.lower() == ".pdf" and parts.fragment.startswith("page="):
                    url = ("./" if route[0] == language["slug"] else "../" + route[0] + "/") + "resources/" + route[1] + ".pdf#" + parts.fragment
                elif route and match["attribute"] == "href":
                    fragment = unquote(parts.fragment)
                    anchor = headings.get(aliases.get(target, target), {}).get(fragment, route[1])
                    url = ("" if route[0] == language["slug"] else "../" + route[0] + "/") + "#" + anchor
                elif target.is_file() and match["attribute"] == "src":
                    url = copy_asset(target, target_folder)
                    if article_collection and page is not None:
                        if target.name == article_covers.get(path.stem):
                            page["cover"] = url
                        elif target.suffix.lower() == ".svg":
                            page.setdefault("cover", url)
                elif parts.path:
                    url = original(target) + ("#" + parts.fragment if parts.fragment else "")
                return match["prefix"] + match["q"] + escape(url, quote=True) + match["q"]

            return attributes.sub(rewrite, markup)

        for page in language["entries"]:
            path = page.pop("path")
            page["full"] = rewrite_links(page["full"], path, page)
            if homepage_cover := homepage_covers.get(path.stem):
                page["homeCover"] = copy_asset((path.parent / "图表" / homepage_cover).resolve(), target_folder)
        config = {key: language[key] for key in ("slug", "title", "label", "description", "cover", "notes", "resources")}
        config["sections"] = []
        topic_intros = language.get("topic_intros", {})
        topic_templates = []
        if standalone or language["slug"] in ("java", "python"):
            descriptions = {
                "Java基础语法": "从类与对象开始，掌握语法、集合与常用方法。",
                "MyBatis": "连接 Java 与数据库，理解映射、查询与事务。",
                "Spring": "从核心机制到 Web 应用，逐步串起框架知识。",
                "实战日志": "记录项目接手、接口测试与问题排查的过程。",
                "python基础语法": "变量、容器与函数，从例子中理解 Python 的表达。",
                "Python基础语法": "变量、容器与函数，从例子中理解 Python 的表达。",
                "Python后端": "把语法用到接口、数据库与后端服务中。",
                "环境与依赖管理": "整理解释器、虚拟环境与项目依赖的使用方法。",
                "习题": "先独立作答，再对照答案和补充理解。",
                "课件": "按需要查阅课堂讲义、数据分析与建模资料。",
                "Docker": "理解镜像、容器与网络，用 Dockerfile 和 Compose 交付服务。",
                "DevOps": "从 Git 与 Maven 到 CI/CD，串起构建、验证与发布。",
                "数据库与中间件": "查阅 MySQL、Nginx、EMQX、MinIO 与流媒体服务的原理和用法。",
                "运维与服务部署": "沿着换热站与 ANIC 项目，回顾环境搭建、部署、迁移和排障。",
                "Kubernetes": "围绕工作负载、服务与配置，整理 Kubernetes 编排和 Helm 实践。",
                "可观测性": "通过日志、指标与链路追踪，逐步看清服务的运行状态。",
                "微服务": "理解服务的拆分、通信与协作，逐步建立系统视角。",
                "云计算基础": "从云计算体系结构与虚拟化入手，查阅分布式计算、存储和云安全课件。",
                "进行中": "按主线与副线查看当前计划，沿着实际任务和阶段验收继续推进。",
                "阶段性完成": "保留已经阶段性完成的学习路线，按需要回顾与复习。",
                "已结束或舍弃": "查阅旧版安排与历史方向；当前执行以进行中的计划为准。",
                "学习方法": "回顾 AI 辅助学习的方法、独立实践与复盘要求。",
                "标记语言": "查阅 Markdown 与 LaTeX 的表达和排版方法，逐步补充 HTML 与 CSS。",
                "JavaScript": "从变量、函数和异步到 DOM 操作，结合 JSON 理解数据交互。",
                "Vue": "连接响应式、组件与项目工具，查阅 Vue 3 与 npm 的使用方法。",
                "基础知识": "理解模型原理、核心组件与应用开发，结合补充笔记理清易混淆概念。",
                "Agent": "查阅 Agent 原理、工具用法、工作方法与实践记录。",
                "AI实践记录": "直接阅读 Python 实践代码，回顾 API 调用、流式输出与错误处理。",
                "提示词模板": "查阅笔记整理、知识点练习与学习计划模板，按需要复制使用。",
                "错题与易错点": "回顾曾经出错的概念、原因与正确理解，在复习中巩固知识。",
            }
            section_keys = list(dict.fromkeys(page["section"] for page in language["entries"]))
            descriptions.update(language.get("section_descriptions", {}))
            topic_descriptions = {
                "MySQL": "从关系表、SQL 和索引入手，结合练习理解查询与数据管理。",
                "Nginx": "沿着请求路径，理解反向代理、负载均衡与部署配置。",
                "EMQX": "从 MQTT 发布订阅入手，连接物联网设备与消息服务。",
                "MinIO": "理解存储桶与对象，通过 S3 兼容接口和 Java SDK 存取文件。",
                "SRS": "串起推流、流媒体服务和播放，搭建直播链路。",
                "换热站项目": "查看值守平台界面、数据流和部署排障记录。",
                "待学": "收纳本板块尚未填写正文的笔记，补充内容后自动回到正常目录。",
            }
            if cloud:
                section_keys.sort(key=lambda key: (group_names.get(key.casefold(), len(group_order)), key))
            for key in section_keys:
                entries = [page for page in language["entries"] if page["section"] == key]
                cover = language.get("section_covers", {}).get(key)
                if cover and not (target_folder / "阅读资源" / cover).is_file():
                    raise FileNotFoundError(f"Missing section cover: {cover}")
                config["sections"].append(dict(
                    key=key, id="section-"+hashlib.sha256(key.casefold().encode()).hexdigest()[:12],
                    title=language.get("section_titles", {}).get(key) or (
                        "实践记录" if ai and key == "AI实践记录" else "标记与排版" if frontend and key == "标记语言" else
                        "Python基础语法" if key.casefold() == "python基础语法" else key or "其他笔记"),
                    description=descriptions.get(key, "沿着这个板块的目录，继续阅读与实践。"),
                    count=len(entries), notes=sum(page["kind"] in ("note", "practice") and not page["pending"] for page in entries),
                    pending=sum(page["pending"] for page in entries),
                    cover="阅读资源/" + cover if cover else "",
                    resources=sum(page["kind"] not in ("note", "practice") for page in entries)))
                if cloud or frontend:
                    topic_order = ["MySQL", "Nginx", "EMQX", "MinIO", "SRS", "换热站项目", "ANIC项目"]
                    topic_keys = sorted({page["topic"] for page in entries if page["topic"] and page["topic"] != "待学"},
                                        key=lambda name: (topic_order.index(name) if name in topic_order else len(topic_order), name))
                    topic_keys.append("待学")
                    topics = []
                    topic_covers = language.get("topic_covers", {}).get(key, {})
                    for topic in topic_keys:
                        members = [page for page in entries if page["topic"] == topic]
                        cover = topic_covers.get(topic)
                        if cover and not (target_folder / "阅读资源" / cover).is_file():
                            raise FileNotFoundError(f"Missing topic cover: {cover}")
                        topic_id = "topic-" + hashlib.sha256((key+"/"+topic).casefold().encode()).hexdigest()[:12]
                        if intro_file := topic_intros.get((key, topic)):
                            intro_path = language["folder"] / intro_file
                            if intro_path.is_file():
                                markup = MarkdownIt("commonmark").render(intro_path.read_text(encoding="utf-8-sig"))
                                intro = rewrite_links(markup, intro_path)
                                topic_templates.append(f'<template id="{topic_id}-intro">{intro}</template>')
                        topics.append(dict(key=topic, section=key, title=topic,
                                           id=topic_id,
                                           description=topic_descriptions.get(topic, "查看这个主题的笔记、操作手册与学习资料。"),
                                           cover="阅读资源/" + cover if cover else "",
                                           count=len(members), notes=sum(page["kind"] in ("note", "practice") and not page["pending"] for page in members),
                                           pending=sum(page["pending"] for page in members),
                                           resources=sum(page["kind"] not in ("note", "practice") for page in members)))
                    config["sections"][-1]["topics"] = topics
                    config["sections"][-1]["directNotes"] = any(not page["topic"] for page in entries)
        if cloud:
            config["sectionHero"] = "云计算基础"
            config["redirects"] = {"section-" + hashlib.sha256("待学与拓展".encode()).hexdigest()[:12]: "overview"}
        for old, target in aliases.items():
            if routes[target][0] != language["slug"]:
                continue
            old_id = "note-" + hashlib.sha256(old.relative_to(language["folder"]).as_posix().casefold().encode()).hexdigest()[:12]
            page = next(page for page in language["entries"] if page["id"] == routes[target][1])
            redirects = config.setdefault("redirects", {})
            redirects[old_id] = page["id"]
            for heading in page["headings"]:
                redirects[old_id + heading["id"][len(page["id"]):]] = heading["id"]
        if plans and not any(section["key"] == "学习方法" for section in config["sections"]):
            guide = next((page for page in language["entries"] if page["relative"] == "已结束或舍弃/AI辅助学习指南_软件工程大一.html"), None)
            if guide:
                config.setdefault("redirects", {})["section-" + hashlib.sha256("学习方法".encode()).hexdigest()[:12]] = guide["id"]
        config["languages"] = [dict(slug=item["slug"], title=item["title"]) for item in languages]
        config["source"] = original(language["folder"])
        config["coverUrl"] = ("阅读资源/" if standalone else "../阅读资源/") + language["cover"]
        config["heroLines"] = ["从理解模型，", "到构建智能应用。"] if ai else ["从页面到交互，", "把想法呈现出来。"] if frontend else ["从一个目标，", "到一步步做到。"] if plans else ["从部署一个服务，", "到理解整个系统。"] if cloud else ["从读懂代码，", "到写出自己的理解。"]
        if subject:
            config["heroLines"] = language["hero_lines"]
            config["sectionHeading"] = "阅读目录"
            config["sectionIntro"] = "选择板块，查看笔记或资料。"
        if language.get("article_collection"):
            config["articleCollection"] = True
        config["noteNoun"] = "篇计划记录" if plans else "篇学习笔记"
        config["sectionNoun"] = "个计划分类" if plans else "个学习板块"
        config["resourceNoun"] = "份 HTML 指南" if plans else "份图解与资料"
        config["itemNoun"] = "篇计划" if plans else "篇笔记"
        if frontend:
            config["sectionIntro"] = "选择标记与排版、JavaScript 或 Vue，沿着原笔记继续阅读。"
        if ai:
            config["sidebarMode"] = "all"
            config["sectionHeading"] = "沿着原理、实践与复盘，继续学习。"
            config["sectionIntro"] = "选择基础知识、实践记录、提示词模板或错题，连接理解与动手。"
            config["stats"] = [
                dict(value=sum(page["format"] == "MD" and not page["pending"] for page in language["entries"]), label="篇学习笔记"),
                dict(value=len(config["sections"]), label="个学习板块"),
                dict(value=sum(page["format"] == "PY" for page in language["entries"]), label="份实践代码"),
            ]
        if plans:
            config["kindLabels"] = dict(note="计划", practice="计划", diagram="HTML", pdf="PDF", resource="资料")
            config["sectionHeading"] = "按当前状态，查看学习安排。"
            config["sectionIntro"] = "先按主线与副线查看进行中的计划，再回顾阶段成果和已归档的路线与指南。"
            config["diagramDescription"] = "保留这份指南的原始排版，可在下方阅读或独立打开。"
        config["pending"] = sum(page["pending"] for page in language["entries"])
        math_assets = ""
        if frontend or ai or language.get("math", False):
            math_assets = ('<script>window.MathJax={startup:{typeset:false},loader:{paths:{mathjax:"./mathjax"}},'
                           'tex:{inlineMath:[["\\\\(","\\\\)"]],displayMath:[["\\\\[","\\\\]"]]},'
                           'svg:{fontCache:"local"},options:{skipHtmlTags:["script","noscript","style","textarea","pre","code"]}};</script>')
            if article_collection:
                config["mathScript"] = "mathjax/tex-svg.js"
            else:
                math_assets += '<script defer src="mathjax/tex-svg.js"></script>'
        if ai:
            math_assets += ('<style>'
                            '#catalog{min-height:0;overscroll-behavior:contain}'
                            '.nav-chapters{margin:5px 0 12px 13px;padding-left:10px;border-left:1px solid var(--line)}'
                            '.nav-chapter>summary{padding:7px 0;font-size:11px;line-height:1.7;color:var(--muted);cursor:pointer}'
                            '.nav-chapter>summary>a{color:inherit}.nav-chapter-sections{padding:0 0 7px 8px}'
                            '.nav-outline-link{display:block;padding:6px 4px;font-size:10px;line-height:1.8;color:var(--muted);overflow-wrap:anywhere;border-radius:4px}'
                            '.nav-outline-link:hover,.nav-outline-link.active,.nav-chapter summary>a.active{color:var(--green);background:var(--soft)}'
                            '</style>')
        if reader_mermaid:
            math_assets += ('<script defer src="阅读资源/mermaid.min.js"></script><style>'
                            '.math-display,.mermaid-diagram{max-width:100%;overflow-x:auto;margin:1.5rem 0}'
                            '.mermaid-diagram svg{max-width:100%;height:auto}.diagram-block{margin:1.5rem 0}'
                            '.diagram-block>details>summary{cursor:pointer;font-size:.85rem;opacity:.75}</style>')
        payload = json.dumps(language["entries"], ensure_ascii=False).replace("</", r"<\/")
        text = read_template(PAGE_ROOT / "programming" / "阅读页模板.html")
        parent_crumb = "" if standalone else '<a href="../">编程语言</a><span>/</span>'
        if parent := language.get("parent"):
            parent_crumb = f'<a href="{escape(parent[1], quote=True)}">{escape(parent[0])}</a><span>/</span>'
        for key, value in {"TITLE": escape(language["title"]), "DESCRIPTION": escape(language["description"], quote=True),
                           "CHAPTER_DATA": payload, "LANGUAGE_DATA": json.dumps(config, ensure_ascii=False).replace("</", r"<\/"),
                           "TOPIC_INTROS": "\n".join(topic_templates),
                           "HOME_URL": "../" if standalone else "../../", "PARENT_CRUMB": parent_crumb,
                           "BACK_TEXT": "返回学习导航 ↗" if standalone else "返回编程语言总览 ↗",
                           "BACK_SHORT": "← 学习导航" if standalone else "全部语言 ↗",
                           "READER_TITLE": "学习笔记" if subject else "AI 学习笔记" if ai else "前端学习笔记" if frontend else "学习计划与记录" if plans else "云原生学习笔记" if cloud else "编程语言学习笔记",
                           "DIRECTORY_LABEL": "阅读目录" if subject else "AI 阅读目录" if ai else "前端阅读目录" if frontend else "学习计划目录" if plans else "云原生阅读目录" if cloud else "语言阅读目录",
                           "BRAND_SYMBOL": "▤" if subject or frontend else "✧" if ai else "✓" if plans else "☁" if cloud else "&lt;/&gt;",
                           "BRAND_TAGLINE": escape(language["label"]) if subject else "UNDERSTAND. BUILD. REFLECT." if ai else "STRUCTURE. STYLE. INTERACT." if frontend else "PLAN. PRACTICE. REFLECT." if plans else "BUILD. DEPLOY. UNDERSTAND." if cloud else "READ. CODE. UNDERSTAND.",
                           "SWITCH_HIDDEN": "hidden" if standalone else "", "THEME_KEY": "learning-notes-theme",
                           "MATH_ASSETS": math_assets,
                           "PDF_BASE": "../" if standalone else "../../"}.items():
            text = text.replace("<!--" + key + "-->", value)
        (target_folder / "index.html").write_text(text, encoding="utf-8", newline="\n")
    print(f"Packaged {profile}: {len(languages)} readers, {sum(item['notes'] for item in languages)} notes, "
          f"{sum(item['resources'] for item in languages)} diagrams and materials.")
    return languages


def build_catalogs(output, github, branch, programming, reading_subjects=frozenset(), lab_subjects=frozenset()):
    """Show repository boards first, then the subjects inside each board."""
    template = read_template(PAGE_ROOT / "index.html", catalog=True)
    catalog_covers = {
        "math": "math-hero.webp",
        "software-engineering": "software-engineering-hero-v2.webp",
        "software-testing": "software-testing-hero.webp",
        "computer-organization": "computer-organization-hero-v3.webp",
        "computer-networking": "computer-networking-hero.webp",
        "software-requirements": "software-requirements-hero.webp",
        "general-studies": "general-studies-hero-v2.webp",
        "probability-statistics": "probability-statistics-hero-v2.webp",
        "numerical-analysis": "numerical-analysis-hero-v2.webp",
        "operating-systems": "operating-systems-hero.webp",
        "powershell": "powershell-hero.webp",
    }
    for slug in catalog_covers:
        shutil.copytree(PAGE_ROOT / slug / "阅读资源", output / slug / "阅读资源", dirs_exist_ok=True)

    def repository_url(path):
        if path == REPO:
            return github
        kind = "tree" if path.is_dir() else "blob"
        return f"{github}/{kind}/{quote(branch, safe='')}/{quote(path.relative_to(REPO).as_posix())}"

    def card(title, description, href, label, chips=(), image=None, symbol="·", number=""):
        if title in lab_subjects or title == ENGINEERING_BOARD and lab_subjects & {"计算机组成原理", "计算机网络"}:
            chips = (*chips, "可交互演示")
        art = '<div class="art"><img src="'+escape(image, quote=True)+'" alt="" width="1536" height="1024" loading="lazy" decoding="async" fetchpriority="low"></div>' if image else ""
        mark = '<span class="number">'+escape(number)+'</span>' if image else '<div class="board-mark"><span>'+escape(symbol)+'</span><small class="number">'+escape(number)+'</small></div>'
        arrow = "↗" if urlsplit(href).netloc else "→"
        return '<a class="subject'+('' if image else ' compact')+'" href="'+escape(href, quote=True)+'">'+art+'<div class="subject-copy">'+mark+'<h2>'+escape(title)+'</h2><p>'+escape(description)+'</p><div class="chips">'+''.join('<span>'+escape(chip)+'</span>' for chip in chips)+'</div><strong>'+escape(label)+'<span aria-hidden="true">'+arrow+'</span></strong></div></a>'

    def page(slug, title, heading, description, cards, source, eyebrow, meta, grid="", more="", hero=None, parent=None, index_panel=None):
        destination = output / slug if slug else output
        destination.mkdir(parents=True, exist_ok=True)
        prefix = "../" if slug else ""
        card_count = len(cards)
        if index_panel is not None:
            cards = [index_panel, *cards]
        if hero:
            hero_art = f'<img class="catalog-cover" src="{escape(hero, quote=True)}" alt="" width="1536" height="1024" loading="eager" decoding="async" fetchpriority="high">'
        else:
            hero_art = "<!--HOME_HERO_ART-->" if not slug else ""
        values = {"TITLE": escape(title), "SEO_DESCRIPTION": escape(description, quote=True),
                  "HOME_URL": prefix or "./", "ASSET_BASE": prefix, "REPO_URL": escape(github, quote=True),
                  "BREADCRUMB": ('<nav class="catalog-trail" aria-label="位置"><a href="../">学习笔记</a><span>/</span>'
                                 + ('<a href="'+escape(parent[1], quote=True)+'">'+escape(parent[0])+'</a><span>/</span>' if parent else '')
                                 + '<span>'+escape(title)+'</span></nav>') if slug else '',
                  "EYEBROW": escape(eyebrow), "HEADING": heading, "DESCRIPTION": escape(description),
                  "META": ''.join('<span>'+escape(item)+'</span>' for item in meta), "GRID_CLASS": grid,
                  "SECTION_LABEL": escape(title+"目录" if slug else "知识板块"), "CARD_COUNT": f"{card_count:02d}", "CARDS": ''.join(cards),
                  "CATALOG_MORE": ('<section class="more"><div><h2>从目录，走向理解</h2><p>'
                                   + escape(more or "沿着目录选择内容，再结合原笔记、代码与练习逐步阅读。")
                                   + '</p></div><a href="' + escape(repository_url(source), quote=True)
                                   + '">查看仓库目录 ↗</a></section>') if slug else "",
                  "INTRO_CLASS": "home-intro" if not slug else "with-cover" if hero else "",
                  "HOME_OPENING_OPEN": '<div class="home-opening">' if not slug else "",
                  "HOME_OPENING_CLOSE": '</div>' if not slug else "",
                  "HOME_HEADER_OPEN": '<div class="home-masthead">',
                  "HOME_HEADER_CLOSE": '</div>',
                  "HOME_NAV": "<!--HOME_NAV-->" if not slug else "<!--SUBCATALOG_NAV-->",
                  "HOME_ACTIONS": ('''<nav class="portfolio-actions" aria-label="首页快捷入口">
                    <a class="portfolio-primary" href="#projects">查看代表项目</a>
                    <a href="#all-labs">体验交互实验</a><a href="#about">关于我</a></nav>''') if not slug else "",
                  "HOME_SEARCH": ('<button class="ln-search-trigger" data-site-search type="button" aria-label="全站搜索" '
                                  'aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K">'
                                  '<span class="ln-search-glyph" aria-hidden="true"></span>'
                                  '<span class="ln-search-title">搜索</span> <kbd>Ctrl+K</kbd></button>'),
                  "HERO_ART": hero_art,
                  "READING_TIP": '<p class="reading-tip">通过各科目的阅读目录查阅笔记、课件与习题。</p>' if slug else ""}
        text = template
        for key, value in values.items():
            text = text.replace("<!--"+key+"-->", value)
        if slug and not hero:
            text = text.replace('loading="lazy" decoding="async" fetchpriority="low"',
                                'loading="eager" decoding="async" fetchpriority="high"', 1)
        (destination / "index.html").write_text(text, encoding="utf-8", newline="\n")

    probability_reader = "probability-statistics" in reading_subjects
    math_cards = [
        card("高等数学", "极限与连续、微分与积分，从局部变化到空间里的累积。", "../calculus/", "进入阅读", ("10 章笔记", "16 篇专题", "30 道自测"), "../calculus/阅读资源/calculus-hero.webp", number="01 / CALCULUS"),
        card("线性代数", "向量、矩阵与线性变换，在计算背后理解空间结构。", "../linear-algebra/", "进入阅读", ("7 章笔记", "完整例题", "拓展阅读"), "../linear-algebra/阅读资源/linear-algebra-hero.webp", number="02 / LINEAR ALGEBRA"),
        card("离散数学", "逻辑、集合、关系与图，连接概念、课件与推理。", "../discrete-math/", "进入阅读", ("15 份课件", "笔记与练习", "历年试卷"), "../discrete-math/discrete-math-hero.webp", number="03 / DISCRETE MATHEMATICS"),
        card("概率论与数理统计", "随机事件、随机变量、分布与统计基础。",
             "../probability-statistics/" if probability_reader else repository_url(REPO / "数学/概率论与数理统计"),
             "进入阅读" if probability_reader else "查看原笔记", ("章节笔记", "分类习题") if probability_reader else ("仓库目录",),
             "../probability-statistics/阅读资源/probability-statistics-hero-v2.webp", number="04 / PROBABILITY"),
        card("数值分析", "数值计算方法，后续继续整理。", repository_url(REPO / "数学/README.md"), "查看学习规划", ("计划补充",), "../numerical-analysis/阅读资源/numerical-analysis-hero-v2.webp", number="05 / NUMERICAL ANALYSIS"),
    ]
    page("math", "数学", '从变化到结构，<br>让理解<em>连起来。</em>', "选择一门科目，沿着概念、例题与公式建立知识框架。",
         math_cards, REPO / "数学", "MATHEMATICS / SUBJECTS", ("5 门科目", f"{3 + probability_reader} 个在线阅读入口", "课件与练习"),
         "math-catalog", hero="阅读资源/"+catalog_covers["math"])

    language_cards = [card(item["title"], item["description"], item["slug"]+"/", "进入阅读",
                           (str(item["notes"])+" 篇笔记", str(item["resources"])+" 份图解与资料"),
                           "阅读资源/"+item["cover"], number=str(index).zfill(2)+" / "+item["label"])
                      for index, item in enumerate(programming, 1)]
    page("programming-languages", "编程语言", '从一条语句，<br>到<em>独立解决问题。</em>',
         "读懂语法，写下例子，把疑问留给下一次实践。选择一门语言，继续积累自己的理解。",
         language_cards, REPO / "编程语言", "PROGRAMMING / LANGUAGES",
         (str(len(programming))+" 门语言", str(sum(item["notes"] for item in programming))+" 篇笔记", "语法 · 练习 · 实践"),
         "programming-catalog", "语言各有表达，学习始终相通。先理解基础，再在代码和项目中验证。",
         "阅读资源/programming-hero.webp")

    boards = {
        "云原生": ("cloud-native", "容器、服务部署与云原生实践。", "☁"),
        "AI": ("ai", "人工智能基础、工具与学习记录。", "✧"),
        "编程语言": ("programming-languages", "C 与 C++、Java 等语言知识与实践记录。", "</>"),
        ENGINEERING_BOARD: ("software-engineering", "从数字逻辑与计算机组成，到软件需求、建模与设计。", "⌗"),
        OPERATING_SYSTEMS_BOARD: ("operating-systems", "查阅 Linux 和 PowerShell 笔记，按场景对照两种命令行的用法。", "$"),
        "数学": ("math", "高等数学、线性代数、离散数学与概率统计。", "∑"),
        "算法": ("algorithms", "数据结构课程、竞赛专题、源码与分类练习。", "⌘"),
        "前端基础": ("front-end", "页面结构、样式、交互与前端基础知识。", "〈〉"),
        "学习计划": ("learning-plans", "学习目标、阶段计划与进度记录。", "✓"),
        "通识与拓展": ("general-studies", "跨学科阅读、通识知识与延伸思考。", "∞"),
    }
    root_cards = []
    index_links = []
    non_subjects = {"docs", "scripts", "simulators", "demos", PRODUCT_BUSINESS_BOARD}
    candidates = [p for p in REPO.iterdir() if p.is_dir() and not p.name.startswith('.') and p.name not in non_subjects]
    candidates.sort(key=lambda p: (list(boards).index(p.name) if p.name in boards else len(boards), p.name))
    for index, path in enumerate(candidates, 1):
        slug, description, symbol = boards.get(path.name, ("section-"+hashlib.sha256(path.name.encode()).hexdigest()[:8], "按目录查阅这个板块的学习笔记。", "·"))
        index_links.append((path.name, slug + "/index.html"))
        if path.name=="数学":
            root_cards.append(card(path.name, description, "math/", "选择数学科目", ("高等数学", "线性代数", "离散数学"), "math/阅读资源/"+catalog_covers["math"], number=f"{index:02d} / MATHEMATICS"))
            continue
        if path.name=="算法":
            root_cards.append(card(path.name, description, "algorithms/", "进入算法阅读", ("9 章课程", "19 篇专题与源码", "8 份题单"), "algorithms/algorithms-hero.webp", number=f"{index:02d} / ALGORITHMS"))
            continue
        if path.name == OPERATING_SYSTEMS_BOARD:
            cover = "阅读资源/" + catalog_covers[slug]
            root_cards.append(card(path.name, description, slug+"/", "选择阅读主题",
                                   ("Linux", "PowerShell", "命令对照"), slug+"/"+cover,
                                   number=f"{index:02d} / OPERATING SYSTEMS"))
            system_cards = [
                card("Linux", "查阅文件、权限和进程管理命令，练习 Shell 脚本。", "../linux/", "进入阅读",
                     ("命令大全", "Shell", "习题"), "../linux/linux-hero.webp", number="01 / LINUX"),
                card("PowerShell", "从常用命令和对象管道入手，排查 Windows 开发环境故障。",
                     "../powershell/", "进入阅读", ("命令大全", "对象管道", "故障排查"),
                     "../powershell/阅读资源/"+catalog_covers["powershell"], number="02 / POWERSHELL"),
                card("Linux 与 PowerShell 命令对照表", "按文件、进程、网络等任务查找两种命令行的对应写法。",
                     repository_url(path / "Linux与PowerShell命令对照表.md"), "查看对照表", symbol=symbol,
                     number="03 / COMMAND REFERENCE"),
            ]
            page(slug, path.name, '操作系统<br>与<em>命令行</em>', description, system_cards, path,
                 "OPERATING SYSTEMS / SHELLS", ("Linux", "PowerShell", "跨平台命令对照"),
                 "directory-catalog", hero=cover)
            continue
        if path.name=="编程语言":
            root_cards.append(card(path.name, "从语法、习题到框架与项目，在代码中积累理解。", "programming-languages/", "选择语言",
                                   tuple(item["title"] for item in programming), "programming-languages/阅读资源/programming-hero.webp",
                                   number=str(index).zfill(2)+" / PROGRAMMING"))
            continue
        if path.name=="云原生":
            root_cards.append(card(path.name, "从容器、数据库到项目部署，沿着实践记录理解系统。", "cloud-native/", "进入云原生阅读",
                                   ("Docker 与 DevOps", "数据库与中间件", "项目部署与排障"), "cloud-native/阅读资源/cloud-native-hero.webp",
                                   number=str(index).zfill(2)+" / CLOUD NATIVE"))
            continue
        if path.name=="学习计划":
            root_cards.append(card(path.name, "查看当前学习路线、阶段成果与历史计划，沿着任务持续实践。", "learning-plans/", "查看学习计划",
                                   ("进行中", "阶段性完成", "历史计划"), "learning-plans/阅读资源/learning-plans-hero.webp",
                                   number=str(index).zfill(2)+" / LEARNING PLANS"))
            continue
        if path.name=="前端基础":
            root_cards.append(card(path.name, "从页面结构、脚本交互到 Vue 组件，结合笔记与示例逐步理解。", "front-end/", "进入前端阅读",
                                   ("标记与排版", "JavaScript 与 JSON", "Vue 与 npm"), "front-end/阅读资源/frontend-hero.webp",
                                   number=str(index).zfill(2)+" / FRONTEND"))
            continue
        if path.name == "AI":
            root_cards.append(card(path.name, "从模型原理到 API 实践，在笔记、代码与复盘中理解人工智能。", "ai/", "进入 AI 阅读",
                                   ("基础知识", "实践与模板", "错题与易错点"), "ai/阅读资源/ai-hero-v2.webp",
                                   number=str(index).zfill(2)+" / ARTIFICIAL INTELLIGENCE"))
            continue
        if path.name == ENGINEERING_BOARD:
            subjects = {
                "计算机组成原理": ("computer-organization", "从数字逻辑、组合与时序电路，到运算器和存储系统。"),
                "计算机网络": ("computer-networking", "从以太网交换、分层封装，到数据包的跨网转发与路由选择。"),
                "软件需求与分析": ("software-requirements", "从需求确定与可视化建模，到软件分析、设计和质量管理。"),
                "软件测试": ("software-testing", "面向 Java 后端，学习用例设计、接口测试与集成测试。"),
            }
            children = sorted((p for p in path.iterdir() if not p.name.startswith('.') and p.name != "README.md"),
                              key=lambda p: (not p.is_dir(), p.name))
            subject_cards = []
            for child in children:
                if not child.is_dir():
                    subject_cards.append(card(child.stem, "查阅仓库中的原始学习文件。", repository_url(child), "查看原文件", symbol=symbol))
                    continue
                subject_slug, subject_description = subjects.get(child.name, (
                    "software-"+hashlib.sha256(child.name.encode()).hexdigest()[:8], "沿着原目录查阅笔记、课件与学习资料。"))
                entries = sorted((p for p in child.iterdir() if not p.name.startswith('.') and p.name != "README.md"),
                                 key=lambda p: (not p.is_dir(), p.name))
                subject_hero = "阅读资源/"+catalog_covers[subject_slug] if subject_slug in catalog_covers else None
                subject_cards.append(card(child.name, subject_description, "../"+subject_slug+"/",
                                          "进入阅读" if subject_slug in reading_subjects else "查看科目目录",
                                          (str(len(entries))+" 个目录与文件",),
                                          image=f"../{subject_slug}/{subject_hero}" if subject_hero else None, symbol=symbol))
                if subject_slug in reading_subjects:
                    continue
                subject_heading = escape(child.name)+'，<br>从概念<em>走向理解。</em>'
                entry_descriptions = {}
                if subject_slug == "software-testing":
                    subject_heading = '从设计用例，<br>到<em>验证结果。</em>'
                    entry_descriptions = {
                        "知识笔记": "查阅 JUnit、Mockito、测试断言、覆盖率与 CI 的方法和示例。",
                        "软件测试实践记录": "记录 Spring Boot 测试案例、执行证据和易错点。",
                    }
                entry_cards = [card(entry.stem if entry.is_file() else entry.name,
                                    entry_descriptions.get(entry.name, "打开仓库目录，查看原始笔记与学习资料。"
                                                           if entry.is_dir() else "查阅仓库中的原始学习文件。"),
                                    repository_url(entry), "查看仓库目录" if entry.is_dir() else "查看原文件",
                                    ("目录" if entry.is_dir() else entry.suffix[1:].upper() or "文件",), symbol=symbol)
                               for entry in entries]
                page(subject_slug, child.name, subject_heading,
                     subject_description, entry_cards, child, "SOFTWARE & COMPUTING / SUBJECT",
                     (str(len(entries))+" 个目录与文件", "原始学习记录"), "directory-catalog", hero=subject_hero,
                     parent=(path.name, "../software-engineering/"))
            cover = "software-engineering/阅读资源/"+catalog_covers["software-engineering"]
            root_cards.append(card(path.name, description, "software-engineering/", "选择工程科目",
                                   tuple(p.name for p in children if p.is_dir()), cover,
                                   number=str(index).zfill(2)+" / SOFTWARE & COMPUTING"))
            page("software-engineering", path.name, '从计算基础，<br>走向<em>软件系统。</em>', description,
                 subject_cards, path, "SOFTWARE ENGINEERING & COMPUTING", (str(len(subject_cards))+" 个科目与文件", "基础 · 需求 · 设计"),
                 "directory-catalog", "先选择科目，再按原目录查阅章节笔记、课堂课件与习题资料。",
                 hero="阅读资源/"+catalog_covers["software-engineering"])
            continue
        children = sorted((p for p in path.iterdir() if not p.name.startswith('.') and p.name!="README.md"), key=lambda p: (not p.is_dir(),p.name))
        cover = slug+"/阅读资源/"+catalog_covers[slug] if slug in catalog_covers else None
        number = str(index).zfill(2) + (" / " + slug.replace("-", " ").upper() if cover else "")
        root_cards.append(card(path.name, description, slug+"/", "进入阅读" if slug in reading_subjects else "打开板块",
                               (str(len(children))+" 个目录与文件",), cover, symbol=symbol, number=number))
        if slug in reading_subjects:
            continue
        child_cards = [card(child.stem if child.is_file() else child.name, "打开仓库目录，查看原始笔记与学习资料。" if child.is_dir() else "查阅仓库中的原始学习文件。", repository_url(child), "查看仓库目录" if child.is_dir() else "查看原文件", ("目录" if child.is_dir() else child.suffix[1:].upper() or "文件",), symbol=symbol) for child in children]
        page(slug, path.name, escape(path.name)+'，<br>沿着目录<em>继续探索。</em>', description, child_cards, path, "LEARNING NOTES / "+slug.upper(), (str(len(children))+" 个目录与文件", "原始学习记录"), "directory-catalog", hero="阅读资源/"+catalog_covers[slug] if cover else None)
    index_art = "quick-index-art.webp"
    shutil.copyfile(PAGE_ROOT / "shared" / index_art, output / index_art)
    quick_index = quick_index_panel("学科分类", "SUBJECT INDEX", index_links, quick_index_image(index_art, (1728, 910)))
    page("", "学习笔记", '从一本笔记，<br>走向<em>更完整的理解。</em>',
         "专注 Java 后端、云原生基础设施与 AI 应用工程。通过项目、故障复盘与交互实验，记录如何验证工程判断。",
         root_cards, REPO, "Decent · 软件工程学生", ("寻找实习机会",), "root-catalog",
         index_panel=quick_index)
    print(f"Packaged learning catalog: {len(root_cards)} repository boards and a mathematics subject directory.")


def build(output, repository, branch):
    output = output.resolve()
    if output == REPO or REPO.is_relative_to(output):
        raise ValueError("The output must not replace the repository or its parent.")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
        raise ValueError("Expected repository in owner/name format.")
    generate_calculus()
    generate_linear_algebra()
    output.mkdir(parents=True, exist_ok=True)
    github = "https://github.com/" + repository
    targets = {(source / "速查笔记.html").resolve(): output / slug / "index.html"
               for slug, source in SUBJECTS}

    def link(url, source, destination):
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path:
            return url
        # HTML fragments assembled at runtime are handled by their JSON source.
        if any(character in parts.path for character in ("'", '"', "+")):
            return url
        target = (source / unquote(parts.path)).resolve()
        if target in targets:
            relative = Path(os.path.relpath(targets[target].parent, destination)).as_posix()
            return relative + "/" + ("#" + parts.fragment if parts.fragment else "")
        if not target.is_relative_to(REPO):
            raise ValueError(f"Link outside repository: {url}")
        if not target.exists():
            raise FileNotFoundError(f"Missing link target: {target}")
        relative = quote(target.relative_to(REPO).as_posix())
        kind = "tree" if target.is_dir() else "blob"
        return f"{github}/{kind}/{quote(branch, safe='')}/{relative}" + (
            "#" + parts.fragment if parts.fragment else "")

    def markup(text, source, destination):
        return HREF.sub(lambda match: match["prefix"] + match["q"] +
                        link(match["url"], source, destination) + match["q"], text)

    for slug, source in SUBJECTS:
        destination = output / slug
        destination.mkdir(parents=True, exist_ok=True)
        text = (source / "速查笔记.html").read_text(encoding="utf-8")
        text = text.replace(OFFLINE_CONTACT_ASSETS, "", 1)
        match = DATA.search(text)
        if not match:
            raise ValueError(f"No embedded note data in {source}")
        pages = json.loads(match[2])
        for page in pages:
            if page.get("source"):
                page["source"] = link(page["source"], source, destination)
            for field in ("summary", "full"):
                page[field] = markup(page[field], source, destination)
        payload = json.dumps(pages, ensure_ascii=False).replace("</", r"<\/")
        text = text[:match.start(2)] + "<!--PROTECTED_NOTE_DATA-->" + text[match.end(2):]
        text = markup(text, source, destination)
        text = text.replace("<!--PROTECTED_NOTE_DATA-->", payload)
        text = text.replace("<span>我的学习笔记</span>", '<a href="../">学习笔记</a><i aria-hidden="true">/</i><a href="../math/">数学</a>')
        text = text.replace("</head>", '<link rel="icon" href="../favicon.png" type="image/png"><style>.breadcrumb{min-width:0}.breadcrumb b{min-width:0;overflow:hidden;text-overflow:ellipsis}.breadcrumb>a,.top-actions{flex-shrink:0}</style></head>')
        (destination / "index.html").write_text(text, encoding="utf-8", newline="\n")
        shutil.copytree(source / "阅读资源", destination / "阅读资源", dirs_exist_ok=True)
    build_discrete(output, github, branch)
    labs = discover_labs(REPO)
    build_algorithms(output, github, branch, labs)
    build_linux(output, github, branch)
    programming = build_programming(output, github, branch)
    build_cloud_native(output, github, branch)
    build_learning_plans(output, github, branch)
    build_frontend(output, github, branch)
    build_ai(output, github, branch)
    reading_subjects = build_subject_readers(output, github, branch)
    build_catalogs(output, github, branch, programming, reading_subjects, {lab.subject for lab in labs})
    optimize_site_covers(output)
    shutil.copyfile(PAGE_ROOT / "favicon.png", output / "favicon.png")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    build_navigation(output, REPO, PAGE_ROOT, github, branch, DATA, READER_CONFIG, labs)
    project_pages = sorted((output / "projects").glob("*/index.html")) if (output / "projects").is_dir() else []
    labs_index = [output / "labs/index.html"] if (output / "labs/index.html").is_file() else []
    optimize_site_covers(output, pages=(output / "index.html", *labs_index, *project_pages))
    optimize_large_webp_assets(output)
    prune_unreferenced_covers(output)
    build_manifest(output, repository)
    inject_social_meta(output, repository, github)
    build_sitemap_and_robots(output, repository)
    build_404_page(output, github, repository)
    validate(output)
    print("Validated static resources and page links.")


def optimize_large_webp_assets(output, max_width=1400, min_bytes=350_000):
    """Shrink oversized non-responsive WebP hero/section assets in output without altering filenames."""
    from io import BytesIO
    from PIL import Image

    optimized = 0
    saved = 0
    for path in sorted(output.rglob("*.webp")):
        if "pdfjs" in path.parts or re.search(r"-[0-9a-f]{12}-\d+\.webp$", path.name):
            continue
        orig_len = path.stat().st_size
        if orig_len < min_bytes:
            continue
        try:
            with Image.open(path) as im:
                if max(im.size) > max_width:
                    scale = max_width / max(im.size)
                    im = im.resize(
                        (max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))),
                        Image.Resampling.LANCZOS,
                    )
                buf = BytesIO()
                im.save(buf, format="WEBP", quality=82, method=4)
                data = buf.getvalue()
        except Exception:
            continue
        if len(data) < orig_len * 0.9:
            path.write_bytes(data)
            optimized += 1
            saved += orig_len - len(data)
    if optimized:
        print(f"Compressed {optimized} large secondary WebP assets in output (-{saved / 1024 / 1024:.2f} MiB).")


def prune_unreferenced_covers(output):
    """Remove unreferenced source cover copies in output once responsive variants replace them."""
    output = output.resolve()
    referenced = set()
    for page in output.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        for attr in re.findall(r'\b(?:src|href)="([^"]+)"', text):
            parts = urlsplit(html.unescape(attr))
            if not parts.scheme and not parts.netloc and parts.path:
                referenced.add((page.parent / unquote(parts.path)).resolve())
        for srcset in re.findall(r'\bsrcset="([^"]+)"', text):
            for entry in srcset.split(","):
                url = entry.strip().split()[0] if entry.strip() else ""
                if url:
                    referenced.add((page.parent / unquote(url)).resolve())
    candidates = [
        output / "quick-index-art.webp",
        output / "shared" / "home-book-chip.webp",
        output / "shared" / "about-bird.webp",
        output / "shared" / "lab-index-art.webp",
        output / "shared" / "product-index-art.webp",
        *list((output / "shared" / "project-covers").glob("*.webp")),
        *list((output / "shared" / "lab-covers").glob("*.webp")),
    ]
    removed = 0
    for path in candidates:
        if path.is_file() and not re.search(r"-[0-9a-f]{12}-\d+\.webp$", path.name) and path.resolve() not in referenced:
            path.unlink()
            removed += 1
    if removed:
        print(f"Pruned {removed} unreferenced full-size cover copies from output.")


def _canonical_page_url(page, output, site_base):
    rel = page.relative_to(output).as_posix()
    if page.name == "index.html":
        rel_dir = page.parent.relative_to(output).as_posix()
        return site_base if rel_dir == "." else f"{site_base}{quote(rel_dir)}/"
    return f"{site_base}{quote(rel)}"


def _extract_page_description(text, title):
    if desc_m := re.search(r'<meta\s+name="description"\s+content="([^"]*)"', text):
        val = html.unescape(desc_m[1]).strip()
        if val:
            return val, True
    for pat in (
        r'<p[^>]+class="[^"]*(?:lead|subtitle|sub|intro)[^"]*"[^>]*>(.*?)</p>',
        r"<main[^>]*>.*?<p[^>]*>(.*?)</p>",
        r"<p[^>]*>(.*?)</p>",
    ):
        if m := re.search(pat, text, re.S):
            plain = re.sub(r"<[^>]+>", " ", m[1])
            plain = re.sub(r"\s+", " ", html.unescape(plain)).strip()
            if len(plain) >= 12:
                return (plain[:157] + "…") if len(plain) > 160 else plain, False
    return f"{title} — Learning Notes 学习笔记与交互实验", False


def build_manifest(output, repository):
    """Generate a basic Web App Manifest for home-screen shortcuts and browser theming."""
    _, repo_name = repository.split("/", 1)
    manifest = {
        "name": "学习笔记 · Learning Notes",
        "short_name": "学习笔记",
        "description": "专注 Java 后端、云原生基础设施与 AI 应用工程。通过项目、故障复盘与交互实验，记录如何验证工程判断。",
        "start_url": f"/{repo_name}/",
        "scope": f"/{repo_name}/",
        "display": "standalone",
        "background_color": "#f7f8f4",
        "theme_color": "#25634b",
        "icons": [
            {"src": "favicon.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        ],
    }
    (output / "manifest.webmanifest").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def inject_social_meta(output, repository, github=None):
    """Add description, theme-color, icons, manifest, Open Graph, Twitter Card, canonical, and JSON-LD."""
    owner, repo_name = repository.split("/", 1)
    site_base = f"https://{owner.lower()}.github.io/{repo_name}/"
    github_url = github or f"https://github.com/{repository}"
    home_text = (output / "index.html").read_text(encoding="utf-8")
    default_img = None
    if m := re.search(r'srcset="[^"]*(shared/home-book-chip-[0-9a-f]{12}-1200\.webp)', home_text):
        default_img = site_base + m[1]
    elif (output / "favicon.png").is_file():
        default_img = site_base + "favicon.png"

    for page in sorted(output.rglob("*.html")):
        if "pdfjs" in page.parts or page.name == "404.html":
            continue
        text = page.read_text(encoding="utf-8")
        if 'property="og:title"' in text:
            continue
        title_m = re.search(r"<title>(.*?)</title>", text, re.S)
        if not title_m:
            continue
        title = html.unescape(title_m[1]).strip()
        desc, has_desc = _extract_page_description(text, title)
        page_url = _canonical_page_url(page, output, site_base)
        rel_root = os.path.relpath(output, page.parent).replace("\\", "/")
        prefix = "" if rel_root == "." else rel_root + "/"
        image_url = default_img
        for pat in (
            r'<figure class="project-hero-cover">.*?srcset="[^"]*,\s*([^\s"]+)\s+\d+w"',
            r'<img[^>]+class="catalog-cover"[^>]+srcset="[^"]*,\s*([^\s"]+)\s+\d+w"',
            r'<figure class="hero-illustration">.*?srcset="[^"]*,\s*([^\s"]+)\s+\d+w"',
        ):
            if im := re.search(pat, text, re.S):
                resolved = (page.parent / unquote(im[1])).resolve()
                if resolved.is_relative_to(output) and resolved.is_file():
                    image_url = site_base + quote(resolved.relative_to(output).as_posix())
                    break
        tags = []
        if not has_desc:
            tags.append(f'<meta name="description" content="{escape(desc, quote=True)}">')
        if 'name="theme-color"' not in text:
            tags.append('<meta name="theme-color" content="#f7f8f4">')
        if 'rel="apple-touch-icon"' not in text and (output / "favicon.png").is_file():
            tags.append(f'<link rel="apple-touch-icon" href="{escape(prefix + "favicon.png", quote=True)}">')
        if 'rel="manifest"' not in text and (output / "manifest.webmanifest").is_file():
            tags.append(f'<link rel="manifest" href="{escape(prefix + "manifest.webmanifest", quote=True)}">')
        tags.extend([
            f'<link rel="canonical" href="{escape(page_url, quote=True)}">',
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="Learning Notes · 学习笔记">',
            f'<meta property="og:title" content="{escape(title, quote=True)}">',
            f'<meta property="og:description" content="{escape(desc, quote=True)}">',
            f'<meta property="og:url" content="{escape(page_url, quote=True)}">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{escape(title, quote=True)}">',
            f'<meta name="twitter:description" content="{escape(desc, quote=True)}">',
        ])
        if image_url:
            tags.append(f'<meta property="og:image" content="{escape(image_url, quote=True)}">')
            tags.append(f'<meta name="twitter:image" content="{escape(image_url, quote=True)}">')
        rel_posix = page.relative_to(output).as_posix()
        ld = None
        if rel_posix == "index.html":
            ld = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "WebSite",
                        "name": "学习笔记 · Learning Notes",
                        "url": site_base,
                        "description": desc,
                        "inLanguage": "zh-CN",
                    },
                    {
                        "@type": "Person",
                        "name": "Decent",
                        "jobTitle": "软件工程学生",
                        "url": site_base,
                        "sameAs": [github_url],
                    },
                ],
            }
        elif rel_posix.startswith("projects/") and page.name == "index.html":
            ld = {
                "@context": "https://schema.org",
                "@type": "SoftwareSourceCode",
                "name": title,
                "description": desc,
                "url": page_url,
                "codeRepository": github_url,
                "inLanguage": "zh-CN",
                "author": {"@type": "Person", "name": "Decent", "url": site_base},
            }
            if image_url:
                ld["image"] = image_url
        if ld:
            ld_json = json.dumps(ld, ensure_ascii=False).replace("</", r"<\/")
            tags.append(f'<script type="application/ld+json">{ld_json}</script>')
        page.write_text(text.replace("</head>", "\n  " + "\n  ".join(tags) + "\n</head>", 1),
                        encoding="utf-8", newline="\n")


def build_sitemap_and_robots(output, repository):
    """Generate sitemap.xml and robots.txt for search engine discovery."""
    owner, repo_name = repository.split("/", 1)
    site_base = f"https://{owner.lower()}.github.io/{repo_name}/"
    urls = []
    for page in sorted(output.rglob("*.html")):
        if "pdfjs" in page.parts or page.name == "404.html":
            continue
        rel = page.relative_to(output).as_posix()
        loc = _canonical_page_url(page, output, site_base)
        priority = "1.0" if rel == "index.html" else "0.8" if (rel.startswith("projects/") or rel in ("labs/index.html", "practice/index.html")) else "0.7"
        urls.append(f"  <url><loc>{escape(loc)}</loc><priority>{priority}</priority></url>")
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (output / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {site_base}sitemap.xml\n"
    (output / "robots.txt").write_text(robots, encoding="utf-8", newline="\n")


def build_404_page(output, github, repository):
    """Generate a self-contained themed 404 page that works at any URL depth on GitHub Pages."""
    _, repo_name = repository.split("/", 1)
    theme_js = (PAGE_ROOT / "shared" / "theme.js").read_text(encoding="utf-8")
    repo_url = escape(github, quote=True)
    html_404 = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>页面未找到 · 学习笔记</title>
  <link rel="icon" href="favicon.png" type="image/png">
  <script>{theme_js}</script>
  <style>
    :root, html[data-theme="light"] {{
      color-scheme: light; --bg: #f7f8f4; --paper: #fff; --ink: #243a30; --muted: #607267;
      --green: #25634b; --soft: #e8f0e6; --line: #dce4d9; --gold: #8c6d2f;
      --serif: 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun', serif;
      --sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
    }}
    :root[data-theme="dark"] {{
      color-scheme: dark; --bg: #222d27; --paper: #2b3831; --ink: #eef4ec; --muted: #b8c9bc;
      --green: #b7e2ba; --soft: #364f40; --line: #455c4e; --gold: #e4c683;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; min-height: 100dvh; display: grid; place-items: center; padding: 28px 20px;
      background: var(--bg); color: var(--ink); font: 15px/1.8 var(--sans);
    }}
    .card {{
      width: min(640px, 100%); padding: clamp(28px, 4.5vw, 46px);
      background: var(--paper); border: 1px solid var(--line); border-radius: 18px;
      box-shadow: 0 12px 40px rgba(24, 42, 34, .06);
    }}
    .kicker {{
      display: inline-flex; align-items: center; gap: 10px;
      font: 600 12px/1.4 ui-monospace, 'Cascadia Mono', Consolas, monospace;
      letter-spacing: .14em; color: var(--gold);
    }}
    .kicker::before {{ content: ""; width: 22px; height: 1px; background: currentColor; }}
    h1 {{ margin: 14px 0 12px; font: 600 clamp(28px, 4vw, 40px)/1.3 var(--serif); }}
    p {{ margin: 0 0 24px; color: var(--muted); }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 10px 12px; }}
    .actions a, .actions button {{
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      min-height: 42px; padding: 8px 16px; border-radius: 9px;
      border: 1px solid var(--line); background: var(--paper); color: var(--green);
      font: 600 14px/1.4 var(--sans); text-decoration: none; cursor: pointer;
    }}
    .actions .primary {{ background: var(--green); border-color: var(--green); color: var(--bg); }}
    .actions a:hover, .actions button:hover {{ border-color: var(--green); background: var(--soft); color: var(--green); }}
    .actions .primary:hover {{ background: var(--green); color: var(--bg); opacity: .92; }}
    .links {{
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px;
      margin-top: 24px; padding-top: 20px; border-top: 1px solid var(--line);
    }}
    .links a {{
      display: flex; justify-content: space-between; align-items: center; padding: 10px 12px;
      border: 1px solid var(--line); border-radius: 10px; background: var(--bg);
      color: var(--ink); font-size: 13.5px; font-weight: 550; text-decoration: none;
    }}
    .links a:hover {{ border-color: var(--green); color: var(--green); }}
    @media (max-width: 520px) {{ .links {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <main class="card">
    <div class="kicker">ERROR 404 · NOT FOUND</div>
    <h1>这页笔记可能已经移动了</h1>
    <p>你访问的路径在当前站点中不存在。可以从首页重新进入，或直接前往交互式实验室与工程实战目录。</p>
    <div class="actions">
      <a class="primary" data-site-link href="./">返回首页</a>
      <a data-site-link href="labs/">交互式实验室</a>
      <a data-site-link href="practice/">全部工程实战</a>
      <button type="button" class="catalog-theme" aria-label="切换深色模式" aria-pressed="false">深色</button>
    </div>
    <nav class="links" aria-label="常用入口">
      <a data-site-link href="projects/student-course/"><span>代表项目</span><span aria-hidden="true">→</span></a>
      <a data-site-link href="cloud-native/"><span>云原生阅读页</span><span aria-hidden="true">→</span></a>
      <a data-site-link href="ai/"><span>AI 工程阅读页</span><span aria-hidden="true">→</span></a>
      <a href="{repo_url}"><span>GitHub 仓库</span><span aria-hidden="true">↗</span></a>
    </nav>
  </main>
  <script>
    (() => {{
      const prefix = '/{escape(repo_name, quote=True)}/';
      if (location.protocol.startsWith('http') && location.pathname.startsWith(prefix)) {{
        for (const a of document.querySelectorAll('a[data-site-link]')) {{
          const raw = a.getAttribute('href').replace(/^\\.\\//, '');
          a.href = prefix + raw;
        }}
        const icon = document.querySelector('link[rel="icon"]');
        if (icon) icon.href = prefix + 'favicon.png';
      }}
    }})();
  </script>
</body>
</html>
"""
    (output / "404.html").write_text(html_404, encoding="utf-8", newline="\n")


def validate(output):
    class ResourceParser(HTMLParser):
        def __init__(self, page):
            super().__init__()
            self.page = page

        def handle_starttag(self, tag, attributes):
            attrs = dict(attributes)
            target = attrs.get("href") if tag in ("a", "link") else attrs.get("src") if tag in ("script", "img", "iframe") else None
            targets = [target] if target else []
            if tag == 'img':
                targets.extend(item.strip().split()[0] for item in attrs.get('srcset', '').split(',') if item.strip())
            for target in targets:
                parts = urlsplit(target)
                if parts.scheme or parts.netloc or not parts.path:
                    continue
                path = (self.page.parent / unquote(parts.path)).resolve()
                if not path.is_relative_to(output) or not path.exists():
                    raise FileNotFoundError(f"{self.page.name}: {target}")

    for page in output.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        parser = ResourceParser(page)
        parser.feed(text)
        config_match = READER_CONFIG.search(text)
        if config_match:
            config = json.loads(config_match[2])
            for item, field in reader_cover_fields(config):
                cover = item.get(field)
                if cover:
                    parser.feed('<img src="' + escape(cover, quote=True) + '">')
            for field in ("articleSearchUrl", "mathScript", "mermaidScript"):
                if script := config.get(field):
                    parser.feed('<script src="' + escape(script, quote=True) + '"></script>')
        match = DATA.search(text)
        if match:
            for entry in json.loads(match[2]):
                parser.feed(entry.get("summary", ""))
                parser.feed(entry.get("projectPanel", ""))
                if body := entry.get("bodyUrl"):
                    parser.feed('<script src="' + escape(body, quote=True) + '"></script>')
                    parser.feed(read_article_data(page.parent / body))
                else:
                    parser.feed(entry.get("full", ""))
                for resource in ("pdf", "embed", "download", "cover", "homeCover"):
                    if entry.get(resource):
                        parser.feed('<a href="' + escape(entry[resource], quote=True) + '"></a>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", "scpcddk/Learning-Notes"))
    parser.add_argument("--branch", default="main")
    parser.add_argument("--serve", nargs="?", const=8768, type=int, metavar="PORT",
                        help="Serve the built site on 127.0.0.1 (default port: 8768).")
    arguments = parser.parse_args()
    build(arguments.output, arguments.repository, arguments.branch)
    if arguments.serve is not None:
        class PreviewHandler(SimpleHTTPRequestHandler):
            # Windows registry associations can otherwise map .mjs to text/plain.
            extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                              ".mjs": "text/javascript", ".js": "text/javascript",
                              ".wasm": "application/wasm"}

        handler = partial(PreviewHandler, directory=str(arguments.output.resolve()))
        with ThreadingHTTPServer(("127.0.0.1", arguments.serve), handler) as server:
            print(f"Local preview: http://127.0.0.1:{arguments.serve}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

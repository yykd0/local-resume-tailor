# Local Resume Tailor · 本地简历定制

把一份经历母稿按岗位说明整理成可编辑的 Word 和同版 PDF。支持中文和英文。离线模式保留原句，按岗位相关词调整每段经历内的要点顺序，并输出 JD 与经历的匹配线索。接入自己的 Gemini 账号后，可以让模型改写首稿、逐句审阅、匿名比较整页。项目以命令行运行，适合个人电脑、服务器和容器。

## 用虚构示例跑一次

安装 Python 3.10+ 和 LibreOffice Writer。Windows 标准安装位置会自动识别，其他位置可用环境变量 `SOFFICE` 指定可执行文件。中文排版建议安装 Noto Sans CJK、Noto Serif CJK。

```sh
python -m pip install .
resume-tailor tailor --master examples/master.json --jd examples/job.txt --out work/draft
resume-tailor build --master work/draft/master.json --template editorial --out work/resume
resume-tailor verify --master work/draft/master.json --folder work/resume
```

打开 `work/resume/resume.docx` 或 `work/resume/resume.pdf`。两个文件来自同一份 Word。构建会核对 PDF 文字和页数。默认一页，允许两页时传 `--max-pages 2`。每次使用新输出目录，以便同时保留初稿和复审稿。

## 容器部署

```sh
docker build -t local-resume-tailor .
docker run --rm -v "${PWD}:/work" local-resume-tailor tailor --master examples/master.json --jd examples/job.txt --out work/draft-docker
docker run --rm -v "${PWD}:/work" local-resume-tailor build --master work/draft-docker/master.json --out work/docker-resume
docker run --rm -v "${PWD}:/work" local-resume-tailor verify --master work/draft-docker/master.json --folder work/docker-resume
```

在包含示例的仓库根目录运行以上命令。Linux 可添加 `--user "$(id -u):$(id -g)"`，让输出归当前用户。容器提供 LibreOffice 和中英文字体。仅执行离线命令时可以添加 `--network none`。

## 使用自己的内容与版式

将自己的文件放在仓库外，或放在默认忽略的 `work/`。母稿格式见 `examples/master.json`。每一栏包含标题和条目，每条经历可有时间、职务和多个要点。用 `kind` 指定 `edu`、`exp`、`venture`、`project`、`lead`、`skills` 或 `other`。照片可选，使用 `--photo path/to/portrait.jpg`。

| 版式 | 排版 |
|---|---|
| `chronicle` | 通栏编年，可直接按母稿调整栏目次序 |
| `editorial` | 宽主栏展示经历，浅色侧栏放教育、校园与技能 |
| `portfolio` | 色带分节，项目名称使用衬线标题 |

项目另含 20 套原生 Word 版式的字段映射。运行 `resume-tailor templates` 可查看名称和匹配原件的 SHA-256。持有相应原件并有使用权时，可用 `--template <编号> --source <本地.docx或.dotx>` 保留原件设计。这些映射针对特定版本，第三方原件由部署者自行提供。三套内置原创版式可以直接运行。

## 七步工作流

1. 准备 JD 和母稿。用 `tailor` 得到 `analysis.json` 和岗位母稿。离线分析中的句子编号对应输入母稿，词面匹配只供编辑选材。
2. 检查经历顺序、事实和正文语言，再确定首稿。想让模型协助改写时，为 `tailor` 加 `--ai`。
3. 从本地选版并运行 `build`。查看首稿整页，确认字号、留白、章节位置、日期和照片。
4. 运行 `review` 对实际 PDF 逐句审阅。先用 `apply` 把选中的意见写入新母稿，再编辑结构，重新导出并复审。
5. 运行 `compare` 让模型接收两份 PDF 和 JD，两轮交换 A/B 顺序。查看岗位依据和视觉判断；证据失败会报错，低置信度或两轮不一致会得到 `uncertain`。
6. 对最终输出运行 `verify`，再人工检查实际页面、项目链接和网申解析效果。`verified` 仅表示当前文件和母稿通过技术核对。
7. 按需要交付 Word/PDF。线下使用者可以自行完成内容复核，系统不自动投递。

### 可选 Gemini 审阅

在运行环境中配置 `GEMINI_API_KEY` 和账户可用的 `GEMINI_MODEL`。在线步骤向 Google Gemini 官方接口发送材料。逐句审稿发送 PDF 提取文字、JD 和可选岗位分析；盲评发送两份完整 PDF（包括照片）、提取文字及 JD。容器可通过两个 `-e` 参数传入已有环境变量。离线命令无需密钥。

```sh
resume-tailor review --master work/draft/master.json --pdf work/resume/resume.pdf --jd examples/job.txt --analysis work/draft/analysis.json --out work/first-review.json
resume-tailor apply --master work/draft/master.json --review work/first-review.json --accept 2.1.1.1 --out work/revised.json
resume-tailor build --master work/revised.json --template editorial --out work/final
resume-tailor review --master work/revised.json --pdf work/final/resume.pdf --jd examples/job.txt --out work/final-review.json
resume-tailor compare --baseline work/resume/resume.pdf --final work/final/resume.pdf --jd examples/job.txt --out work/comparison.json
```

将示例的 `--accept` 编号换成实际回执中决定采纳的 `revise` 项。对照的基准也可以是同语言的通用稿。原始母稿如有修改，应重新送审。默认忽略本地输出、照片、文档和环境配置。仅示例和源码进入项目。

## 开发与许可

```sh
python -m unittest discover -s tests -v
```

项目代码、提示词、虚构示例和三套内置原创排版使用 MIT 许可，见 `LICENSE`。部署者提供的原件和第三方依赖分别遵循各自的许可。

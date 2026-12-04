# 安装与使用指南

根据你的实际经历与目标岗位 JD，针对性定制简历，并导出可编辑的 Word 和同版 PDF。支持中文和英文。离线模式保留原句，按岗位相关词调整每段经历内的要点顺序，并输出 JD 与经历的匹配线索。接入自己选择的模型或审稿服务后，可以让模型改写首稿、逐句审阅、匿名比较整页。项目以命令行运行，适合个人电脑、服务器和容器。

[返回项目首页](../README.md)

所有命令均从仓库根目录执行。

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

### 可配置的模型与独立审稿

使用 `--config examples/config.json`（放在子命令前）或环境变量 `RESUME_TAILOR_CONFIG`。分别配置 models.tailor、models.review、models.compare，models.default 作为默认值。未配置时继续读取 GEMINI_API_KEY 和 GEMINI_MODEL。配置文件只保存密钥的环境变量名称。在线步骤会向所选服务发送相应简历信息；离线步骤无需模型。

| provider | 适用接口 |
|---|---|
| openai | OpenAI-compatible Chat Completions，例如 OpenAI、DeepSeek、Qwen、Ollama；填写模型 ID、base_url、api_key_env（本地无密钥可省略）。不支持 JSON mode 时设 json_mode=false。 |
| gemini | Gemini generateContent API，支持自定义 base_url。 |
| anthropic | Claude Messages API。 |
| custom | 任意模型、审稿服务或本地评分器，adapter 指定 Python module:function，签名为 (instruction, parts, settings) -> dict。 |

parts 为包含 text 或 inlineData（base64 PDF）的列表。自定义审稿器需返回相应提示词规定的 JSON 结构。所有结果仍经过现有校验。整页对比需要模型能够读取 PDF；OpenAI-compatible 和 Anthropic 适配器须显式设置 supports_pdf=true，并确认具体模型及服务支持 PDF 输入。文本模型可进行逐句审稿。

### 任意来源的模板

使用 `--template placeholder --source your-layout.docx` 载入任意自行设计或合法获取的 Word 模板。在 Word 正文、表格或页眉页脚放置占位符，每个占位符须在一个连续文本格式区间内。姓名、联系方式使用 `{{name}}`、`{{contact}}`；各栏目使用 `{{edu}}`、`{{exp}}`、`{{venture}}`、`{{project}}`、`{{lead}}`、`{{skills}}`、`{{other}}`；照片位置可用 `{{photo}}`。栏目内容按母稿展开，保留占位符文字样式与页面结构。

自定义模板来源可在配置的 templates 中注册名字和 adapter（Python module:function）。签名为 (master, source, photo, output, settings) -> None，负责取得合法模板并生成 output 指定的 DOCX。随后统一导出 PDF、检查页数与文字完整性。第三方模板 API、其他文档引擎或动态模板库均可通过这个接口接入。仅安装和配置可信适配器。任意没有占位符的现成 Word 需要相应映射或适配器。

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

项目代码、提示词、虚构示例和三套内置原创排版使用 MIT 许可，见 [LICENSE](../LICENSE)。部署者提供的原件和第三方依赖分别遵循各自的许可。

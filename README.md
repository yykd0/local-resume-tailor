<div align="center">

# 简历定制工具

**根据你的实际经历与目标岗位 JD，针对性定制简历。**

一份经历母稿，适配不同的求职机会。从岗位分析、内容优化到排版和审稿，生成可以直接编辑的 Word 和 PDF。

![MIT License](https://img.shields.io/badge/license-MIT-39785a)
![Version](https://img.shields.io/badge/release-v1.1.0-39785a)
![Language](https://img.shields.io/badge/language-中文%20%7C%20English-405e78)

[下载最新版](https://github.com/yykd0/local-resume-tailor/releases/latest) · [安装与使用指南](docs/guide.md) · [问题反馈](https://github.com/yykd0/local-resume-tailor/issues)

</div>

## 为每个岗位准备一份更有针对性的简历

投递不同岗位时，招聘者关注的能力、经验和成果往往不同。这款工具帮助你围绕岗位要求组织真实经历，并选择合适的简历排版。既适合在校生找实习、参加校招，也适合有工作经验的求职者。

## 主要功能

| 功能 | 帮你完成的事情 |
| --- | --- |
| **岗位分析** | 了解 JD 的重点，找出与个人经历相关的能力和证据。 |
| **简历定制** | 按岗位调整经历的表达和优先级，支持中英文。 |
| **自由选版** | 从内置设计、本地 Word 或自定义模板库选择适合的版式。 |
| **独立审稿** | 可接入独立模型逐句提出修改意见，并比较两版简历的内容与整体设计。 |
| **双格式交付** | 从同一份简历导出可编辑 Word 和 PDF，检查文字完整性及页数。 |

## 版式预览

<img src="docs/template-preview.jpg" alt="Editorial、Chronicle、Portfolio 三套内置简历版式的实际导出预览" width="100%">

*以上为工具使用虚构经历生成的实际简历。*

内置三套设计，并提供 20 套外部 Word 原件的字段映射。你也可以使用自己设计或合法取得的模板，通过占位符或扩展接口接入其他版式。

## 如何使用

1. **准备**：整理自己的真实教育背景、实习、工作、项目与技能，提供目标岗位 JD。
2. **定制**：根据岗位要求优化经历表达，并确定简历内容。
3. **选版**：选择模板，生成 Word 与 PDF。
4. **审稿**：检查岗位契合度、语言和整页布局，选择有价值的修改建议。
5. **导出**：核对最终文件，保留适合该岗位的版本。

## 自由选择模型与部署方式

支持 OpenAI、Claude、Gemini、DeepSeek、Qwen、Ollama 和自定义接口。你可以分别选择负责内容生成、独立审稿和视觉对比的模型，也可以在无模型的情况下使用基础离线流程。

工具可以部署在自己的电脑或服务器上。默认离线处理；启用在线模型或第三方服务时，相应资料将发送给所选服务。

## 开始使用

目前提供命令行版本，支持 Python 和 Docker 部署。详细的安装步骤、示例、模型配置与模板扩展方式请见 **[安装与使用指南](docs/guide.md)**。

欢迎通过 [Issues](https://github.com/yykd0/local-resume-tailor/issues) 提出建议或报告问题。项目采用 [MIT 许可证](LICENSE)，欢迎贡献新的模板和模型适配器。

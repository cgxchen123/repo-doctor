# Changelog

本项目变更记录，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [0.1.1] - 2027-01-01

### 修复

- `local-links` 不再把围栏代码块（三个反引号或三个波浪线开头）和行内代码里的 `[x](path)` 示例当成真实链接，避免对技术文档大量误报
- `large-files`、`secrets` 等目录遍历跳过 `.gradle`、`target`、`.tox`、`.eggs`、`.next`、`.cache` 等构建缓存目录

### 变更

- `extract_headings` 与 `local-links` 共用同一套围栏代码块识别逻辑（支持 ` ``` ` 与 `~~~`，按开围栏的字符和长度匹配闭合）

## [0.1.0] - 2027-01-01

### 新增

- 仓库健康检查核心（`repo_doctor/checks.py`）：
  - `required-files`：检查 README、LICENSE、`.gitignore`、CI 配置、CONTRIBUTING
  - `readme-sections`：检查 README 的快速开始、用法、贡献、许可证章节（支持中英文标题，忽略代码块内的标题）
  - `local-links`：扫描 Markdown 中的本地链接，报告失效链接及行号
  - `secrets`：扫描文本文件中的 AWS Access Key、GitHub Token、Slack Token 和私钥块
  - `large-files`：检查超过阈值的大文件
- 命令行入口（`repo_doctor/cli.py`）：`path`、`--json`、`--max-file-mb`、`--exit-zero`、`--version`
- 单元测试（`tests/`）：覆盖全部检查项、报告格式化与 CLI 退出码
- GitHub Actions CI：Python 3.10–3.13 矩阵运行测试并自检本仓库

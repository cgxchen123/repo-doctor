# Changelog

本项目变更记录，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [0.44.0] - 2027-01-03

### 新增

- 新增 `workflow-pull-request-target` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中非注释行使用 `pull_request_target` 触发时报告 warning，精确到行号；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 6 项检查测试（285 → 291）

## [0.43.0] - 2027-01-02

### 新增

- 新增 `workflow-deprecated-commands` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中非注释行出现 `::set-output`、`::save-state`、`::set-env`、`::add-path` 时报告 warning，精确到行号；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 6 项检查测试（279 → 285）

## [0.42.0] - 2027-01-02

### 新增

- 新增 `docs-index` 检查：根目录 `docs/` 下（含子目录）的每个 `.md` 文件未在 `README.md` 中提及（相对路径或文件名）时报 warning；缺 `docs/` 目录或 `README.md` 跳过；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 7 项检查测试（272 → 279）

## [0.41.0] - 2027-01-02

### 新增

- 新增 `package-fields` 检查：根目录 `package.json` 缺必填字段时报告——`name`、`version` 缺失或为空报 error，`description`、`license` 缺失报 warning，`scripts` 缺失或为空对象报 warning；无 `package.json`、无效 JSON 或非对象跳过；支持 `disable`
- `tests/test_checks.py` 新增 6 项检查测试（266 → 272）

## [0.40.0] - 2027-01-02

### 新增

- 新增 `markdown-headings` 检查：Markdown 文件（`.md` / `.markdown`）中标题级别一次跳过两级以上（如 `#` 后直接 `###`）时报 warning，精确到该标题行号；首个标题可为任意级别，围栏代码块里的内容不算，`#` 后无空格不算标题；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 7 项检查测试（259 → 266）

## [0.39.0] - 2027-01-02

### 新增

- 新增 `workflow-paths` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `paths:` 与 `paths-ignore:` 列表里的 glob 模式在仓库中匹配不到任何文件时报 warning，精确到模式所在行号；支持 `**` 递归与 `**/` 零层目录、引号与行尾注释，行内 `paths: [...]` 写法跳过；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 7 项检查测试（252 → 259）

## [0.38.0] - 2027-01-02

### 新增

- 新增 `package-scripts` 检查：根目录 `package.json` 的 `scripts` 中 `node` / `python` / `python3` / `bash` / `sh` / `bun` 命令引用的本地脚本文件不存在时报 warning；支持 `&&` / `||` / `;` 多命令，跳过 `--check` 等选项与 `-c` / `-e` / `-m` 内联代码或模块；无 `package.json`、无 `scripts` 或无效 JSON 跳过；支持 `disable`
- `tests/test_checks.py` 新增 7 项检查测试（245 → 252）

## [0.37.0] - 2027-01-02

### 新增

- 新增 `workflow-job-timeout` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `jobs:` 下的 job 没有设置 `timeout-minutes` 时报 warning，精确到 job 定义行号；注释行与步骤 `with:` 里的同名输入不算；支持 `ignore` 与 `disable`
- `.github/workflows/ci.yml` 的 `test` job 设置 `timeout-minutes: 15`
- `tests/test_checks.py` 新增 7 项检查测试（238 → 245）

## [0.36.0] - 2027-01-02

### 新增

- 新增 `license-mismatch` 检查：根目录 `package.json` 的 `license` 字段（字符串或 `{ "type": "..." }`）与 LICENSE 文件内容不一致时报 warning；支持 MIT、Apache-2.0、GPL / LGPL / AGPL、BSD、ISC、MPL-2.0、Unlicense 等常见 SPDX 标识，`UNLICENSED`、组合表达式或未知标识跳过；支持 `disable`
- `tests/test_checks.py` 新增 6 项检查测试（232 → 238）

## [0.35.0] - 2027-01-02

### 新增

- 新增 `workflow-action-refs` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `uses:` 引用可变分支（`@main`、`@master`、`@HEAD`、`@latest` 或 `@refs/heads/...`）或缺少 `@ref` 时报 warning，精确到行号；本地 action、`docker://` 与含 `${{` 表达式的引用跳过；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 7 项检查测试（225 → 232）

## [0.34.0] - 2027-01-02

### 新增

- 新增 `markdown-tables` 检查：Markdown 文件（`.md` / `.markdown`）中表格的表头行与分隔行列数不一致时报 warning，精确到表头行号；转义竖线 `\|` 不算列分隔，围栏代码块里的内容不算；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 6 项检查测试（219 → 225）

## [0.33.0] - 2027-01-01

### 新增

- 新增 `markdown-fences` 检查：Markdown 文件（`.md` / `.markdown`）中的代码围栏（```` ``` ```` 或 `~~~`）到文件结束仍未闭合时报 warning，精确到打开行号；关闭行须与打开行同字符且长度不短于打开行；支持 `ignore` 与 `disable`
- `tests/test_checks.py` 新增 5 项检查测试（214 → 219）

## [0.32.0] - 2027-01-01

### 新增

- 新增 `readme-image-alt` 检查：README 中的 Markdown 图片替代文本为空，或 HTML `<img>` 缺少 `alt` 属性 / `alt` 为空时报 warning，精确到行号；围栏代码块与行内代码忽略，仅检查 Markdown README（`README.md`）
- 扫描时跳过 `.pio`（PlatformIO 构建目录），避免本地库依赖与构建产物干扰结果
- `tests/test_checks.py` 新增 7 项测试（207 → 214）

## [0.31.0] - 2027-01-01

### 新增

- 新增 `gitignore-content` 检查：`.gitignore` 存在但只有空行或 `#` 注释（没有任何有效模式）时报 warning；缺 `.gitignore` 仍由 `required-files` 报 warning
- `tests/test_checks.py` 新增 4 项检查测试（203 → 207）

## [0.30.1] - 2027-01-01

### 修复

- `readme-sections` 与 `readme-title` 只对 Markdown README（`README.md`）生效：`README.rst` / `README.txt` / `README` 不再按 Markdown 标题规则误报缺章节或缺一级标题
- `tests/test_checks.py` 新增 2 项非 Markdown README 跳过测试（201 → 203）

## [0.30.0] - 2027-01-01

### 新增

- `--list-checks` 配合 `--json` 或 `--format json` 输出机器可读的 `{"checks": [{"name", "description"}]}` JSON，便于脚本消费检查清单
- `tests/test_cli.py` 新增 2 项 `--list-checks` JSON 输出测试（199 → 201）

## [0.29.0] - 2027-01-01

### 新增

- 新增 `readme-title` 检查：README 第一个非空行不是一级标题（`# 标题`）时报告 warning；缺 README 仍由 `required-files` 报 error
- `tests/test_checks.py` 新增 4 项检查测试（195 → 199）

## [0.28.0] - 2027-01-01

### 新增

- `secrets` 检查扩展：新增 OpenAI project key（`sk-proj-`）、PyPI API token（`pypi-`）与 Hugging Face token（`hf_`）模式
- `tests/test_checks.py` 新增 3 项密钥检测测试（192 → 195）

## [0.27.0] - 2027-01-01

### 新增

- 新增 `license-content` 检查：LICENSE 文件为空，或内容不含可识别许可证声明（MIT、Apache、GPL / LGPL / AGPL、BSD、MPL、ISC、Unlicense、Creative Commons、All rights reserved 等）时报告 warning；缺 LICENSE 仍由 `required-files` 报 error
- `tests/test_checks.py` 新增 5 项检查测试（187 → 192）

## [0.26.0] - 2027-01-01

### 新增

- 新增 `--format html`：输出单文件 HTML 报告（内联 CSS，按 severity 着色、显示 summary 与 findings 表格，所有字段经 `html.escape` 转义）；多路径时每个仓库一个 `<h2>` 区块，无发现时显示 `no findings - repository looks healthy`
- `tests/test_cli.py` 新增 5 项 HTML 输出测试（182 → 187）

## [0.25.0] - 2027-01-01

### 新增

- `secrets` 检查扩展：新增 GitLab Token（`glpat-`）、Discord Webhook、Google API Key（`AIza`）、Stripe live secret/restricted key（`sk_live_` / `rk_live_`）、Anthropic API Key（`sk-ant-`）模式
- `tests/test_checks.py` 新增 5 项密钥检测测试（177 → 182）

## [0.24.0] - 2027-01-01

### 新增

- 支持在 `pyproject.toml` 的 `[tool.repo-doctor]` 表中配置（字段与 `.repo-doctor.json` 相同：`ignore`、`disable`、`max_file_mb`、`fail_on`、`baseline`）；读取顺序为 `--config` → `.repo-doctor.json` → `[tool.repo-doctor]` → 默认值；Python 3.11+ 使用标准库 `tomllib`，Python 3.10 忽略该表
- `tests/test_config.py` 新增 `PyprojectConfigTests` 8 项（Python 3.11+ 运行，3.10 跳过）

## [0.23.1] - 2027-01-01

### 变更

- README「在 GitHub Actions 中运行」示例的 tarball tag 更新为当前版本 `v0.23.1`
- 新增 `tests/test_metadata.py`：校验 `__version__` 与 `pyproject.toml`、README 安装示例 tag、CHANGELOG 与 ROADMAP 版本条目一致（4 项）

## [0.23.0] - 2027-01-01

### 新增

- 新增 `community-files` 检查（info 级别）：缺 `SECURITY.md`（`docs/SECURITY.md` 也算）、`.github/ISSUE_TEMPLATE/` 为空或不存在、缺 `.github/dependabot.yml`（`.yaml` 也算）时各报一条 info；支持 `--disable community-files`
- `CHECK_DESCRIPTIONS` 加入 `community-files`，`run_all` 增加对应分支

## [0.22.0] - 2027-01-01

### 变更

- README 新增「在 GitHub Actions 中运行」小节：完整 workflow 示例（声明 `permissions: contents: read`、checkout@v7 / setup-python@v7、从 tag 安装、`--format github` 输出注解），并说明可配合 `--baseline` 只拦新增问题

## [0.21.0] - 2027-01-01

### 变更

- `pyproject.toml` 补充 PyPI 元数据：更新 `description`、新增 `project.urls`（Homepage / Repository / Issues / Changelog / Roadmap）与 Python 3.10–3.13、Quality Assurance 等 classifiers
- README 新增「发布到 PyPI」小节，说明 `python -m build` + `twine upload dist/*` 步骤（需要维护者自己的 PyPI token）与发布前版本号一致性检查

## [0.20.0] - 2027-01-01

### 新增

- `.repo-doctor.json` 支持 `baseline` 字段（相对仓库根目录的基线文件路径）：等价于命令行的 `--baseline`，命令行参数优先；多路径时每个仓库读取各自的配置；`baseline` 不是非空字符串或基线文件不可读/格式错误返回 2

## [0.19.0] - 2027-01-01

### 新增

- `--write-baseline PATH`：把当前全部发现写成基线 JSON 文件（`version: 1`、`findings: [{check, path, message}]`，去重排序）后退出 0
- `--baseline PATH`：只报告基线之外的新问题，退出码按过滤后的结果计算；基线文件不存在或格式错误返回 2；只能配合单个路径
- `checks.baseline_payload(findings)`、`load_baseline(text)`、`filter_new_findings(findings, keys)` 与 `BASELINE_VERSION` 常量

## [0.18.0] - 2027-01-01

### 新增

- 新增 `workflow-permissions` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 没有声明 `permissions`（非注释行）时报 warning，提示补充顶层 `permissions` 块；支持 `ignore` 与 `--disable workflow-permissions`
- `CHECK_DESCRIPTIONS` 加入 `workflow-permissions`，`run_all` 增加对应分支

## [0.17.0] - 2027-01-01

### 新增

- `--format junit`：输出 JUnit XML（`<testsuites>` / `<testsuite>` / `<testcase>`），每个仓库一个 testsuite，每条发现一个失败的 testcase（`classname="repo-doctor.<check>"`、`name` 为 `path:line`、`<failure type="<severity>">` 带消息与正文）；没有发现时输出一个通过的 `no findings` testcase；XML 特殊字符自动转义
- `checks.format_junit(reports)` 与 `JUNIT_HEADER` 常量

## [0.16.0] - 2027-01-01

### 变更

- `secrets` 检查扩展模式：GitHub Token 覆盖 `ghp_` / `gho_` / `ghu_` / `ghs_` / `ghr_`（personal、OAuth、user、server、refresh token）；新增 npm Token（`npm_`）与 Slack Webhook URL（`https://hooks.slack.com/services/...`）检测

## [0.15.0] - 2027-01-01

### 新增

- `--output PATH`：把报告写入指定文件而不是标准输出（适用于所有输出格式，如 `--format sarif --output repo-doctor.sarif`）；写入失败时报错并返回 2

## [0.14.0] - 2027-01-01

### 新增

- `--init`：在目标目录（默认当前目录）写入默认 `.repo-doctor.json` 模板（`ignore` / `disable` / `max_file_mb` / `fail_on`）后退出；目录不存在或配置已存在时报错并返回 2
- `config.DEFAULT_CONFIG_TEXT` 默认配置模板

## [0.13.0] - 2027-01-01

### 新增

- `.repo-doctor.json` 新增 `fail_on` 字段（`error` / `warning` / `info`）：把退出码阈值持久化到配置；命令行的 `--fail-on` 优先于配置值
- 多路径检查时每个仓库按各自的配置阈值判断退出码（任一仓库达到阈值即返回 1）
- 配置文件校验：`fail_on` 不是合法级别时报错并返回 2

## [0.12.0] - 2027-01-01

### 新增

- `--format sarif`：输出 SARIF 2.1.0 JSON（`$schema`、`version`、`runs`），每个仓库一个 run，`tool.driver.rules` 来自 `CHECK_DESCRIPTIONS`，`results` 含 `ruleId`、`level`（error / warning / note）、`message` 与 `locations`（有路径与行号时带 `region.startLine`）
- `checks.format_sarif(reports)` 与 `SARIF_SCHEMA`、`SARIF_LEVELS` 常量

## [0.11.0] - 2027-01-01

### 新增

- 新增 `stale-counts` 检查：识别 Markdown 里的 `<!-- repo-doctor:count N "glob" -->` 标记，按 glob 重新统计匹配文件数，不一致时报 error 并给出行号；支持多个 glob（并集去重）、`**` 递归、跳过围栏代码块与忽略路径；无效模式（绝对路径或含 `..`）报 `invalid count pattern`
- `CHECK_DESCRIPTIONS` 加入 `stale-counts`，配置 `disable`、`--disable` 与 `--list-checks` 自动支持；`run_all` 增加对应分支

## [0.10.0] - 2027-01-01

### 新增

- 新增 `merge-conflicts` 检查：扫描文本文件行首的 Git 合并冲突标记（`<<<<<<< `、`||||||| `、`>>>>>>> `），报告文件与行号；`=======` 分隔行与行内出现的标记不报，二进制文件跳过
- `CHECK_DESCRIPTIONS` 加入 `merge-conflicts`，配置 `disable`、`--disable` 与 `--list-checks` 自动支持；`run_all` 增加对应分支

## [0.9.0] - 2027-01-01

### 新增

- `local-links` 检查支持 `.markdown` 扩展名文件
- `local-links` 检查支持 HTML 标签里的本地链接：`<a href>`、`<img src>`、`<source>`、`<video>`、`<audio>`、`<iframe>`（单双引号均可），行内代码里的标签不参与检查

### 修复

- `_local_target` 跳过 `tel:`、`data:`、`javascript:` 与协议相对链接（`//`），避免把 data URI 与外部资源误报为断链

## [0.8.0] - 2027-01-01

### 新增

- `--format github`：输出 GitHub Actions 工作流注解（error → `::error`、warning → `::warning`、info → `::notice`），带 `file` 与 `line` 属性；消息中的 `%` 与换行转义为 `%25`、`%0A`；没有发现时不输出注解
- `checks.format_github(findings, root)` 与 `GITHUB_LEVELS` 级别映射表

## [0.7.0] - 2027-01-01

### 新增

- `--fail-on {error,warning,info}`：设置触发退出码 1 的最低发现级别（默认 `error`），CI 可以选择把 warning 或 info 也当失败
- `--disable CHECK`（可重复）：在命令行关闭指定检查项，与 `.repo-doctor.json` 的 `disable` 合并；未知检查名报错并返回 2
- `checks.SEVERITY_RANK` 级别排序表，供 `--fail-on` 比较级别使用

### 变更

- `--exit-zero` 优先于 `--fail-on`，始终返回退出码 0

## [0.6.0] - 2027-01-01

### 新增

- 支持一次检查多个仓库目录：`repo-doctor path-a path-b`，文本与 Markdown 报告按仓库分段输出
- 多路径 `--json` 输出 `{"reports": [{"root", "summary", "findings"}, ...]}`；单路径保持原有 JSON 结构
- 任一仓库存在 error 时退出码为 1；`--config` 只能配合单个路径使用（多路径时报错并返回 2）

## [0.5.0] - 2027-01-01

### 新增

- `--ignore PATTERN`（可重复）：在命令行追加忽略路径模式，与 `.repo-doctor.json` 的 `ignore` 合并
- `--list-checks`：列出全部检查项及说明后退出，配合配置文件的 `disable` 字段使用
- `CHECK_DESCRIPTIONS` 检查项说明表；`config.py` 的 `CHECK_NAMES` 改为从该表派生

## [0.4.0] - 2027-01-01

### 新增

- `local-links` 检查支持引用式链接定义（`[label]: path`，支持 `<path>` 包裹与可选标题），定义指向不存在的本地文件时报告断链与行号
- 新增 `_local_target` 统一解析行内链接与引用定义的本地目标：跳过 `http(s)`、`mailto`、`#锚点`，去除 `#anchor` 后缀

### 变更

- 行内链接与引用式链接共用同一套目标解析与断链报告逻辑

## [0.3.0] - 2027-01-01

### 新增

- `--format {text,json,markdown}` 输出格式选项：`markdown` 输出带 `Severity / Check / Location / Message` 表头的 Markdown 表格，消息中的 `|` 自动转义，方便贴进 issue 或 pull request 评论
- `format_markdown(findings, root)` 报告格式化函数；无发现时输出 `No findings - repository looks healthy.`
- `--json` 保留为 `--format json` 的等价写法

## [0.2.0] - 2027-01-01

### 新增

- `.repo-doctor.json` 配置文件：默认读取仓库根目录，也可用 `--config PATH` 指定
  - `ignore`：相对路径模式列表，匹配的文件不参与 `local-links`、`secrets`、`large-files` 检查（支持 `*` 通配与目录前缀）
  - `disable`：关闭指定检查项（`required-files`、`readme-sections`、`local-links`、`secrets`、`large-files`）
  - `max_file_mb`：大文件阈值，CLI 的 `--max-file-mb` 优先
- 配置文件不合法（JSON 语法错误、未知字段、未知检查名、非正数阈值、文件不存在）时打印原因并返回退出码 2
- `run_all` 新增 `ignore` 与 `disabled` 参数；`check_local_links`、`check_secrets`、`check_large_files` 支持 `ignore`

### 变更

- `--max-file-mb` 默认值改为 `None`：未显式指定时先取配置文件的 `max_file_mb`，再回退到 `1.0`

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

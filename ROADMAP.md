# Roadmap

## 0.44.0（已完成）

- [x] 新增 `workflow-pull-request-target` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中非注释行使用 `pull_request_target` 触发时报告 warning，精确到行号；支持 `ignore` 与 `disable`
- [x] 新增 6 项检查测试（285 → 291），8 个本地仓库扫描保持 0 findings

## 0.43.0（已完成）

- [x] 新增 `workflow-deprecated-commands` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中非注释行出现 `::set-output`、`::save-state`、`::set-env`、`::add-path` 时报告 warning，精确到行号；支持 `ignore` 与 `disable`
- [x] 新增 6 项检查测试（279 → 285），8 个本地仓库扫描保持 0 findings

## 0.42.0（已完成）

- [x] 新增 `docs-index` 检查：根目录 `docs/` 下（含子目录）的每个 `.md` 文件未在 `README.md` 中提及（相对路径或文件名）时报 warning；缺 `docs/` 目录或 `README.md` 跳过；支持 `ignore` 与 `disable`
- [x] 新增 7 项检查测试（272 → 279），8 个本地仓库扫描保持 0 findings

## 0.41.0（已完成）

- [x] 新增 `package-fields` 检查：根目录 `package.json` 缺必填字段时报告——`name`、`version` 缺失或为空报 error，`description`、`license` 缺失报 warning，`scripts` 缺失或为空对象报 warning；无 `package.json`、无效 JSON 或非对象跳过；支持 `disable`
- [x] 新增 6 项检查测试（266 → 272），8 个本地仓库扫描保持 0 findings

## 0.40.0（已完成）

- [x] 新增 `markdown-headings` 检查：Markdown 文件（`.md` / `.markdown`）中标题级别一次跳过两级以上（如 `#` 后直接 `###`）时报 warning，精确到该标题行号；首个标题可为任意级别，围栏代码块里的内容不算，`#` 后无空格不算标题；支持 `ignore` 与 `disable`
- [x] 新增 7 项检查测试（259 → 266），8 个本地仓库扫描保持 0 findings（同步修正 daily `IMPROVEMENT_RECORD_SPEC.md` 模板标题跳级）

## 0.39.0（已完成）

- [x] 新增 `workflow-paths` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `paths:` 与 `paths-ignore:` 列表里的 glob 模式在仓库中匹配不到任何文件时报 warning，精确到模式所在行号；支持 `**` 递归与 `**/` 零层目录、引号与行尾注释，行内 `paths: [...]` 写法跳过；支持 `ignore` 与 `disable`
- [x] 新增 7 项检查测试（252 → 259），8 个本地仓库扫描保持 0 findings

## 0.38.0（已完成）

- [x] 新增 `package-scripts` 检查：根目录 `package.json` 的 `scripts` 中 `node` / `python` / `python3` / `bash` / `sh` / `bun` 命令引用的本地脚本文件不存在时报 warning；支持 `&&` / `||` / `;` 多命令，跳过 `--check` 等选项与 `-c` / `-e` / `-m` 内联代码或模块；无 `package.json`、无 `scripts` 或无效 JSON 跳过；支持 `disable`
- [x] 新增 7 项检查测试（245 → 252），8 个本地仓库扫描保持 0 findings

## 0.37.0（已完成）

- [x] 新增 `workflow-job-timeout` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `jobs:` 下的 job 没有设置 `timeout-minutes` 时报 warning，精确到 job 定义行号；注释行与步骤 `with:` 里的同名输入不算；支持 `ignore` 与 `disable`
- [x] 8 个仓库的 workflow job 均设置 `timeout-minutes`
- [x] 新增 7 项检查测试（238 → 245），8 个本地仓库扫描保持 0 findings

## 0.36.0（已完成）

- [x] 新增 `license-mismatch` 检查：根目录 `package.json` 的 `license` 字段与 LICENSE 文件内容不一致时报 warning；支持常见 SPDX 标识，`UNLICENSED`、组合表达式或未知标识跳过；支持 `disable`
- [x] 新增 6 项检查测试（232 → 238），8 个本地仓库扫描保持 0 findings

## 0.35.0（已完成）

- [x] 新增 `workflow-action-refs` 检查：`.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `uses:` 引用可变分支（`@main`、`@master`、`@HEAD`、`@latest` 或 `@refs/heads/...`）或缺少 `@ref` 时报 warning，精确到行号；本地 action、`docker://` 与含 `${{` 表达式的引用跳过；支持 `ignore` 与 `disable`
- [x] 新增 7 项检查测试（225 → 232），8 个本地仓库扫描保持 0 findings

## 0.34.0（已完成）

- [x] 新增 `markdown-tables` 检查：Markdown 文件中的表格表头与分隔行列数不一致时报 warning，精确到表头行号；转义竖线 `\|` 不算列分隔，围栏代码块里的内容不算；支持 `ignore` 与 `disable`
- [x] 新增 6 项检查测试（219 → 225），8 个本地仓库扫描保持 0 findings

## 0.33.0（已完成）

- [x] 新增 `markdown-fences` 检查：Markdown 文件中的代码围栏到文件结束仍未闭合时报 warning，精确到打开行号；关闭行须与打开行同字符且长度不短于打开行；支持 `ignore` 与 `disable`
- [x] 新增 5 项检查测试（214 → 219），8 个本地仓库扫描保持 0 findings

## 0.32.0（已完成）

- [x] 新增 `readme-image-alt` 检查：README 中的 Markdown 图片替代文本为空，或 HTML `<img>` 缺少 `alt` 属性 / `alt` 为空时报 warning，精确到行号；围栏代码块与行内代码忽略，仅检查 Markdown README（`README.md`）
- [x] 扫描时跳过 `.pio`（PlatformIO 构建目录），避免本地库依赖与构建产物干扰结果
- [x] 新增 7 项测试（207 → 214），8 个本地仓库扫描保持 0 findings

## 0.31.0（已完成）

- [x] 新增 `gitignore-content` 检查：`.gitignore` 只有空行或注释、没有任何有效模式时报 warning，缺 `.gitignore` 仍由 `required-files` 报 warning
- [x] 新增 4 项检查测试（203 → 207），8 个本地仓库扫描保持 0 findings

## 0.30.1（已完成）

- [x] 修复 `readme-sections` 与 `readme-title` 对 `README.rst` / `README.txt` / `README` 的误报：只对 Markdown README（`README.md`）生效
- [x] 新增 2 项非 Markdown README 跳过测试（201 → 203），8 个本地仓库扫描保持 0 findings

## 0.30.0（已完成）

- [x] `--list-checks` 支持 `--json` / `--format json` 输出机器可读检查清单（`{"checks": [{"name", "description"}]}`）
- [x] 新增 2 项 `--list-checks` JSON 输出测试（199 → 201），8 个本地仓库扫描保持 0 findings

## 0.29.0（已完成）

- [x] 新增 `readme-title` 检查：README 第一个非空行不是一级标题时报 warning，缺 README 仍由 `required-files` 报 error
- [x] 新增 4 项检查测试（195 → 199），8 个本地仓库扫描保持 0 findings

## 0.28.0（已完成）

- [x] `secrets` 新增 OpenAI project key（`sk-proj-`）、PyPI token（`pypi-`）与 Hugging Face token（`hf_`）模式
- [x] 新增 3 项检测测试（192 → 195），8 个本地仓库扫描保持 0 findings（无误报）

## 0.27.0（已完成）

- [x] 新增 `license-content` 检查：LICENSE 文件为空或不含可识别许可证声明时报 warning，缺 LICENSE 仍由 `required-files` 报 error
- [x] 新增 5 项检查测试（187 → 192），8 个本地仓库扫描保持 0 findings

## 0.26.0（已完成）

- [x] 新增 `--format html` 单文件 HTML 报告（内联 CSS、severity 着色、summary 与 findings 表格、`html.escape` 转义、多路径分区块）
- [x] 新增 5 项 HTML 输出测试（健康仓库、发现列表、`&`/`<script>` 转义、多路径）

## 0.25.0（已完成）

- [x] `secrets` 新增 GitLab Token、Discord Webhook、Google API Key、Stripe live key、Anthropic API Key 模式
- [x] 新增 5 项检测测试，8 个本地仓库扫描保持 0 findings（无误报）

## 0.24.0（已完成）

- [x] 支持 `pyproject.toml` 的 `[tool.repo-doctor]` 配置表（字段与 `.repo-doctor.json` 相同），读取顺序 `--config` → `.repo-doctor.json` → `[tool.repo-doctor]` → 默认值
- [x] `PyprojectConfigTests` 8 项：应用 `ignore`/`fail_on`/`max_file_mb`、无表忽略、JSON 与 `--config` 优先、未知字段/检查名与坏 TOML 返回 2

## 0.23.1（已完成）

- [x] README workflow 示例 tarball tag 同步当前版本
- [x] 新增版本一致性测试（`tests/test_metadata.py`，4 项）：`__version__`、`pyproject.toml`、README 安装示例、CHANGELOG、ROADMAP 互相对齐

## 0.23.0（已完成）

- [x] 新增 `community-files` 检查：缺 SECURITY.md、issue 模板或 dependabot 配置时报 info
- [x] 单元测试覆盖缺失/替代路径、`docs/SECURITY.md` 与 `.yaml` 变体、`run_all` 与 disable

## 0.22.0（已完成）

- [x] README 新增「在 GitHub Actions 中运行」完整 workflow 示例（最小权限、从 tag 安装、注解输出、配合基线）

## 0.21.0（已完成）

- [x] `pyproject.toml` 补齐 PyPI 元数据（description、project.urls、classifiers）
- [x] README 新增「发布到 PyPI」小节；实际上传仍需维护者本人的 PyPI token

## 0.20.0（已完成）

- [x] `.repo-doctor.json` 支持 `baseline` 字段（相对仓库根目录），命令行 `--baseline` 优先
- [x] 非法 `baseline` 类型或文件缺失返回 2

## 0.19.0（已完成）

- [x] `--write-baseline PATH` 写出当前发现的基线 JSON 文件
- [x] `--baseline PATH` 只报告新增问题，支持退出码按过滤后结果计算与格式错误返回 2

## 0.18.0（已完成）

- [x] 新增 `workflow-permissions` 检查：workflow 未声明 `permissions` 时报 warning
- [x] 单元测试覆盖有/无 permissions、注释行不算、ignore 与 disable

## 0.17.0（已完成）

- [x] `--format junit` 输出 JUnit XML，供 CI 测试报告组件直接展示
- [x] 无发现时输出通过的 testcase，XML 特殊字符自动转义

## 0.16.0（已完成）

- [x] `secrets` 的 GitHub Token 模式从 `ghp_` 扩展到 `gho_` / `ghu_` / `ghs_` / `ghr_`
- [x] 新增 npm Token（`npm_`）与 Slack Webhook URL 检测

## 0.15.0（已完成）

- [x] `--output PATH` 把报告写入文件而不是标准输出（所有输出格式通用）
- [x] 写入失败报错并返回 2

## 0.14.0（已完成）

- [x] `--init` 在目标目录写入默认 `.repo-doctor.json` 模板；已存在或目录不存在时返回 2
- [x] `config.DEFAULT_CONFIG_TEXT` 默认配置模板

## 0.13.0（已完成）

- [x] `.repo-doctor.json` 新增 `fail_on` 字段（`error` / `warning` / `info`），CLI `--fail-on` 优先于配置
- [x] 多路径按各仓库配置阈值判断退出码；非法 `fail_on` 返回 2

## 0.12.0（已完成）

- [x] `--format sarif` 输出 SARIF 2.1.0（每个仓库一个 run，规则来自 `CHECK_DESCRIPTIONS`，带级别与行号）
- [x] error / warning / info 映射为 SARIF `error` / `warning` / `note`

## 0.11.0（已完成）

- [x] 新增 `stale-counts` 检查：Markdown 中 `<!-- repo-doctor:count N "glob" -->` 标记与实际文件数不一致时报 error
- [x] 支持多个 glob（并集去重）、`**` 递归、代码块跳过与无效模式提示

## 0.10.0（已完成）

- [x] 新增 `merge-conflicts` 检查：行首 Git 冲突标记（`<<<<<<<`、`|||||||`、`>>>>>>>`）报告文件与行号
- [x] `disable` / `--disable` / `--list-checks` 自动包含新检查

## 0.9.0（已完成）

- [x] `local-links` 支持 `.markdown` 扩展名文件
- [x] `local-links` 支持 HTML 标签里的 `href` / `src` 本地链接
- [x] 跳过 `tel:`、`data:`、`javascript:` 与协议相对链接（`//`）

## 0.8.0（已完成）

- [x] `--format github` 输出 GitHub Actions 工作流注解（error / warning / notice，带 `file` 与 `line`）
- [x] 消息中的 `%` 与换行按工作流命令语法转义

## 0.7.0（已完成）

- [x] `--fail-on {error,warning,info}` 设置退出码 1 的最低发现级别（默认 `error`）
- [x] `--disable CHECK`（可重复）在命令行关闭检查项，与配置文件 `disable` 合并，未知检查名返回 2
- [x] `--exit-zero` 优先于 `--fail-on`

## 0.6.0（已完成）

- [x] 多路径批量检查：`repo-doctor path-a path-b`，文本 / Markdown 按仓库分段，JSON 输出 `reports` 数组
- [x] `--config` 限定单路径，多路径时报错返回 2

## 0.5.0（已完成）

- [x] `--ignore PATTERN`（可重复）命令行追加忽略模式，与配置文件的 `ignore` 合并
- [x] `--list-checks` 列出全部检查项及说明

## 0.4.0（已完成）

- [x] `local-links` 支持引用式链接定义（`[label]: path`）检查，支持 `<path>` 与可选标题
- [x] 行内链接与引用定义共用 `_local_target` 解析逻辑

## 0.3.0（已完成）

- [x] `--format markdown` 输出 Markdown 表格报告，消息中的 `|` 自动转义
- [x] `--format {text,json,markdown}` 统一输出格式选择，`--json` 保留兼容

## 0.2.0（已完成）

- [x] `.repo-doctor.json` 配置文件：`ignore` 路径模式、`disable` 检查项、`max_file_mb` 阈值
- [x] `--config PATH` 指定配置文件；默认读取仓库根目录的 `.repo-doctor.json`
- [x] 配置文件校验：未知字段、未知检查名、非正数阈值、JSON 语法错误均返回退出码 2
- [x] 忽略路径与关闭检查项覆盖 `local-links`、`secrets`、`large-files` 等检查

## 0.1.0（已完成）

- [x] 必需文件检查：README、LICENSE、`.gitignore`、CI 配置、CONTRIBUTING
- [x] README 章节检查：快速开始 / 用法 / 贡献 / 许可证（中英文标题）
- [x] Markdown 本地链接检查（精确到行号）
- [x] 密钥模式扫描（AWS Access Key、GitHub Token、Slack Token、私钥块）
- [x] 大文件检查（可配置阈值）
- [x] 文本报告与 `--json` 输出，退出码 0 / 1 / 2
- [x] 单元测试与 GitHub Actions CI

## 下一步

- [ ] 发布到 PyPI，提供 `pipx install repo-doctor`

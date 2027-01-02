# repo-doctor

一个零依赖的仓库健康检查 CLI：用一条命令扫出 README 缺章节或标题、图片缺替代文本、docs/ 下的 Markdown 文件未在 README 提及、缺 LICENSE、package.json license 与 LICENSE 不一致、社区文件缺失、Markdown 本地链接失效、代码围栏未闭合、表格列数不一致、Markdown 标题跳级、疑似密钥泄露、合并冲突残留、文档数字过期、工作流未声明 permissions、工作流 action 使用可变分支、工作流 job 未设置超时、工作流 paths 过滤不匹配任何文件、工作流使用已弃用命令（`::set-output`、`::save-state`、`::set-env`、`::add-path`）、package.json 缺 name/version/description/license/scripts 字段、package.json scripts 引用不存在的本地脚本和超大文件。

- 纯 Python 标准库，`pip install` 或直接 `python -m repo_doctor` 都能跑
- 24 类检查：必需文件、.gitignore 内容、许可证内容、许可证声明一致性、社区文件、README 章节、README 标题、README 图片替代文本、docs 索引、本地链接、Markdown 代码围栏、Markdown 表格列数、Markdown 标题层级、密钥模式、合并冲突、文档数字、工作流权限、工作流 action 引用、工作流 job 超时、工作流 paths 过滤、工作流已弃用命令、package.json 字段、package.json 脚本引用、大文件
- 输出文本、`--json` 或 `--format markdown` / `github` / `sarif` / `junit` / `html` 报告，可直接接进 CI 当门禁
- 支持 `.repo-doctor.json` 或 `pyproject.toml` 的 `[tool.repo-doctor]` 配置忽略路径、关闭检查项与调整大文件阈值
- 扫描时自动跳过 `.git`、`node_modules`、`__pycache__`、`dist`、`.pio` 等目录

## 快速开始

需要 Python 3.10 及以上，无第三方依赖。

```bash
git clone https://github.com/cgxchen123/repo-doctor.git
cd repo-doctor
python -m repo_doctor .
```

作为命令行工具安装：

```bash
pip install .
repo-doctor /path/to/your-repo
```

## 用法

```bash
repo-doctor [path ...] [--json] [--format text|json|markdown|github|sarif|junit|html] [--output PATH] [--max-file-mb N] [--config PATH] [--ignore PATTERN] [--disable CHECK] [--fail-on error|warning|info] [--baseline PATH] [--write-baseline PATH] [--list-checks] [--init] [--exit-zero] [--version]
```

| 参数 | 说明 |
| --- | --- |
| `path ...` | 要检查的一个或多个仓库目录，默认当前目录 `.` |
| `--json` | 输出 JSON（含 `root`、`summary`、`findings`），等价于 `--format json` |
| `--format` | 输出格式：`text`（默认）、`json`、`markdown`、`github`（GitHub Actions 注解）、`sarif`（SARIF 2.1.0）、`junit`（JUnit XML）或 `html`（单文件 HTML 报告） |
| `--output` | 把报告写入指定文件而不是标准输出；写入失败报错并返回 2 |
| `--max-file-mb` | 大文件阈值，单位 MiB，默认取配置文件或 `1.0`，必须大于 0 |
| `--config` | 指定 JSON 配置文件路径，默认依次读取仓库根目录的 `.repo-doctor.json` 与 `pyproject.toml` 的 `[tool.repo-doctor]` |
| `--ignore` | 追加忽略路径模式（可重复），与配置文件的 `ignore` 合并 |
| `--disable` | 关闭指定检查项（可重复），与配置文件的 `disable` 合并；未知检查名报错并返回 2 |
| `--fail-on` | 最低失败级别：`error`、`warning` 或 `info`，默认取配置文件或 `error`；达到该级别即返回退出码 1 |
| `--list-checks` | 列出全部检查项及说明后退出；配合 `--json` 或 `--format json` 输出 `{"checks": [{"name": ..., "description": ...}]}` JSON |
| `--init` | 在目标目录写入默认 `.repo-doctor.json` 模板后退出；目录不存在或配置已存在时报错并返回 2 |
| `--baseline` | 只报告基线文件之外的新问题；基线由 `--write-baseline` 生成；只能配合单个路径；文件不存在或格式错误返回 2 |
| `--write-baseline` | 把当前全部发现写入指定 JSON 基线文件后退出（返回 0）；写入失败返回 2 |
| `--exit-zero` | 始终返回退出码 0，优先级高于 `--fail-on` |
| `--version` | 打印版本号 |

退出码：`0` 没有达到 `--fail-on` 阈值的发现，`1` 存在达到阈值的发现（默认 `error`），`2` 参数、路径或配置文件不合法。

### 配置文件

在仓库根目录放一个 `.repo-doctor.json`，`repo-doctor` 会自动读取（也可以用 `--config PATH` 指定其他路径）：

```json
{
  "ignore": ["docs/generated/**", "*.min.js"],
  "disable": ["secrets"],
  "max_file_mb": 2.0,
  "fail_on": "warning",
  "baseline": "repo-doctor-baseline.json"
}
```

| 字段 | 说明 |
| --- | --- |
| `ignore` | 相对仓库根目录的路径模式列表，匹配的文件不参与 `docs-index`、`local-links`、`markdown-fences`、`markdown-tables`、`markdown-headings`、`secrets`、`merge-conflicts`、`stale-counts`、`workflow-permissions`、`workflow-action-refs`、`workflow-job-timeout`、`workflow-paths`、`workflow-deprecated-commands`、`large-files` 检查；支持 `*` 通配与目录前缀（`vendor` 或 `docs/generated/**`） |
| `disable` | 要关闭的检查项列表，可选 `required-files`、`gitignore-content`、`license-content`、`license-mismatch`、`community-files`、`readme-sections`、`readme-title`、`readme-image-alt`、`docs-index`、`local-links`、`markdown-fences`、`markdown-tables`、`markdown-headings`、`secrets`、`merge-conflicts`、`stale-counts`、`workflow-permissions`、`workflow-action-refs`、`workflow-job-timeout`、`workflow-paths`、`workflow-deprecated-commands`、`package-fields`、`package-scripts`、`large-files`；命令行的 `--disable` 会与该列表合并 |
| `max_file_mb` | 大文件阈值（MiB），CLI 的 `--max-file-mb` 优先于该值 |
| `fail_on` | 最低失败级别，可选 `error`、`warning`、`info`；CLI 的 `--fail-on` 优先于该值 |
| `baseline` | 基线文件路径（相对仓库根目录），等价于命令行的 `--baseline`；CLI 的 `--baseline` 优先于该值；多路径时每个仓库读取各自的配置；文件不存在或格式错误返回 2 |

也可以把同样的配置写在 `pyproject.toml` 的 `[tool.repo-doctor]` 表中（Python 3.11+ 自动读取；未内置 `tomllib` 的 Python 3.10 会忽略该表，请改用 `.repo-doctor.json`）：

```toml
[tool.repo-doctor]
ignore = ["docs/generated/**"]
disable = ["secrets"]
max_file_mb = 2.0
fail_on = "warning"
baseline = "repo-doctor-baseline.json"
```

读取顺序：`--config PATH` → `.repo-doctor.json` → `pyproject.toml` 的 `[tool.repo-doctor]` → 默认值；字段与校验规则同上。

配置文件不合法（JSON/TOML 语法错误、未知字段、未知检查名、非正数阈值或未知 `fail_on` 值）时，命令打印原因并以退出码 2 结束。

也可以运行 `repo-doctor --init` 在目标目录生成默认模板，再按需修改。

### 基线：只报告新增问题

存量仓库可以先把当前发现记为基线，之后只对新增问题报警：

```bash
repo-doctor . --write-baseline .repo-doctor-baseline.json
repo-doctor . --baseline .repo-doctor-baseline.json
```

基线文件是带 `version` 与 `findings` 列表的 JSON（每条记录 `check`、`path`、`message`），不记录行号，所以代码移动不会让旧问题重新出现；同一检查、路径与消息只记一条。修复问题后重新运行 `--write-baseline` 可以收紧基线。`--baseline` 与 `--write-baseline` 只能配合单个路径使用；也可以在 `.repo-doctor.json` 里写 `"baseline": ".repo-doctor-baseline.json"` 持久化基线路径，命令行的 `--baseline` 优先。

### 批量检查多个仓库

```bash
repo-doctor ../repo-a ../repo-b ../repo-c --format markdown
```

多个路径时，文本与 Markdown 报告按仓库分段输出；`--json` 输出 `{"reports": [{"root": ..., "summary": ..., "findings": [...]}, ...]}`（单路径仍保持原来的 `root` / `summary` / `findings` 结构）。任一仓库存在 error 时退出码为 1；`--config` 只能配合单个路径使用。

### GitHub Actions 注解

`--format github` 输出 GitHub Actions 工作流命令，error 映射为 `::error`、warning 映射为 `::warning`、info 映射为 `::notice`，带 `file` 与 `line` 属性，问题会直接标在 Actions 日志与文件上；没有发现时不输出任何注解：

```text
$ python -m repo_doctor . --format github
::error file=README.md,line=12::broken local link: docs/setup.md
::warning file=big.bin::file is 2000000 bytes (limit 1048576)
::notice::missing CONTRIBUTING guide
```

消息中的 `%` 与换行会按工作流命令语法转义为 `%25`、`%0A`。

### 在 GitHub Actions 中运行

下面是一个完整的工作流示例：声明最小权限（它自身也能通过 `workflow-permissions` 检查）、从 tag 安装后运行检查并把问题显示为 Actions 注解；把 tag 换成需要的版本即可：

```yaml
name: repo-doctor
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.12'
      - name: Install repo-doctor
        run: python -m pip install https://github.com/cgxchen123/repo-doctor/archive/refs/tags/v0.43.0.tar.gz
      - name: Repository health
        run: repo-doctor . --format github
```

仓库里提交了基线文件时，把最后一步换成 `repo-doctor . --baseline .repo-doctor-baseline.json --format github`（或在 `.repo-doctor.json` 里配置 `baseline` 字段），这样只会拦下新增问题。

### SARIF 输出

`--format sarif` 输出 SARIF 2.1.0 JSON，可上传到 GitHub Code Scanning 或其它支持 SARIF 的静态分析平台；每个仓库对应一个 run，`tool.driver.rules` 来自 `CHECK_DESCRIPTIONS`：

```bash
repo-doctor . --format sarif --output repo-doctor.sarif
```

error / warning / info 分别映射为 SARIF 的 `error` / `warning` / `note` 级别；带路径与行号的发现会写入 `locations[].physicalLocation.region.startLine`，没有行号的发现（如缺少必需文件）不附带 `locations`。

### JUnit 输出

`--format junit` 输出 JUnit XML，方便 Jenkins、GitLab 或 `dorny/test-reporter` 这类 CI 测试报告组件直接展示；每个仓库对应一个 `<testsuite>`，每条发现对应一个失败的 `<testcase>`（`classname="repo-doctor.<检查项>"`，`name` 为 `path:line`，`<failure type="<级别>">` 的 `message` 与正文带出问题描述）：

```bash
repo-doctor . --format junit --output repo-doctor-junit.xml
```

没有发现时输出一个通过的 `no findings` testcase，让报告里显示为绿色；XML 特殊字符（`&`、`<`、`>`、引号）会自动转义。

### HTML 报告

`--format html` 输出单文件 HTML 报告（内联 CSS，无外部资源），适合存档或发给别人看：每个仓库一个区块，先给出 error / warning / info / total 统计，再按表格列出 severity、check、path、line、message；没有发现时显示 `no findings - repository looks healthy`。所有字段经 `html.escape` 转义，多路径时每个仓库一个 `<h2>` 区块：

```bash
repo-doctor . --format html --output repo-doctor-report.html
```

### 校验文档里的数字

在 Markdown 里用 HTML 注释声明期望的文件数，`stale-counts` 会按 glob 重新计数，不一致时报 error；注释不会显示在渲染后的页面里：

```markdown
总文章数：368 <!-- repo-doctor:count 368 "2026/**/*.md" "2027/**/*.md" -->
```

- 支持一个或多个双引号包裹的 glob，多个 glob 的结果取并集去重；`**` 按递归匹配
- 路径相对仓库根目录，不能以 `/` 开头或包含 `..`，否则报 `invalid count pattern`
- 围栏代码块里的标记不算；被 `--ignore` 或配置 `ignore` 排除的文件不计入

### 检查项

| 检查 | 级别 | 说明 |
| --- | --- | --- |
| `required-files` | error / warning / info | 缺 README、LICENSE 报 error；缺 `.gitignore`、CI 配置报 warning；缺 CONTRIBUTING 报 info |
| `gitignore-content` | warning | `.gitignore` 存在但没有任何有效模式（只有空行或 `#` 注释）时报告；缺 `.gitignore` 仍由 `required-files` 报 warning |
| `license-content` | warning | LICENSE 文件为空，或内容不含可识别的许可证声明（MIT、Apache、GPL / LGPL / AGPL、BSD、MPL、ISC、Unlicense、Creative Commons、All rights reserved 等）时报告；缺 LICENSE 仍由 `required-files` 报 error |
| `license-mismatch` | warning | 根目录 `package.json` 的 `license` 字段（字符串或 `{ "type": "..." }`）与 LICENSE 文件内容不一致时报告；支持 MIT、Apache-2.0、GPL / LGPL / AGPL、BSD、ISC、MPL-2.0、Unlicense 等常见 SPDX 标识，`UNLICENSED`、`SEE LICENSE IN ...`、组合表达式或未知标识跳过 |
| `community-files` | info | 缺 `SECURITY.md`（`docs/SECURITY.md` 也算）、`.github/ISSUE_TEMPLATE/` 不存在或为空、缺 `.github/dependabot.yml`（`.yaml` 也算）时各报一条 info |
| `readme-sections` | warning | README 缺少「快速开始 / 用法 / 贡献 / 许可证」对应章节（中英文标题均可识别，围栏代码块里的标题不算）；仅检查 Markdown README（`README.md`），`.rst`/`.txt` README 跳过 |
| `readme-title` | warning | README 第一个非空行不是一级标题（`# 标题`）时报告；缺 README 不报（由 `required-files` 负责）；仅检查 Markdown README（`README.md`），`.rst`/`.txt` README 跳过 |
| `readme-image-alt` | warning | README 中的 Markdown 图片（`![替代文本](路径)`）替代文本为空，或 HTML `<img>` 缺少 `alt` 属性 / `alt` 为空时报告，精确到行号；围栏代码块与行内代码里的内容不算；仅检查 Markdown README（`README.md`），`.rst`/`.txt` README 跳过 |
| `docs-index` | warning | 根目录 `docs/` 下（含子目录）的每个 `.md` 文件未在 `README.md` 中提及（相对路径或文件名）时报 warning；缺 `docs/` 目录或 `README.md` 跳过；被 `--ignore` 或配置 `ignore` 排除的文件不计入 |
| `local-links` | error | Markdown 里指向本地文件的链接找不到目标，报告精确到行号；扫描 `.md` 与 `.markdown` 文件，支持行内链接、引用式定义（`[label]: path`）与 HTML 标签里的 `href` / `src`（`a`、`img`、`source`、`video`、`audio`、`iframe`，单双引号均可）；`http(s)`、`mailto`、`tel`、`data`、`javascript`、`//` 与 `#锚点` 会跳过，围栏代码块与行内代码里的内容不算 |
| `markdown-fences` | warning | Markdown 文件（`.md` / `.markdown`）中的代码围栏（```` ``` ```` 或 `~~~`）到文件结束仍未闭合时报告，精确到打开行号；关闭行须与打开行同字符且长度不短于打开行；被 `--ignore` 或配置 `ignore` 排除的文件不计入 |
| `markdown-tables` | warning | Markdown 文件（`.md` / `.markdown`）中表格的表头行与分隔行列数不一致时报告，精确到表头行号；转义竖线 `\|` 不算列分隔，围栏代码块里的内容不算；被 `--ignore` 或配置 `ignore` 排除的文件不计入 |
| `markdown-headings` | warning | Markdown 文件（`.md` / `.markdown`）中标题级别一次跳过两级以上（如 `#` 后直接 `###`）时报告，精确到该标题行号；首个标题可为任意级别，围栏代码块里的内容不算，`#` 后无空格不算标题；被 `--ignore` 或配置 `ignore` 排除的文件不计入 |
| `secrets` | error | 文本文件中出现疑似 AWS Access Key、Google API Key（`AIza`）、Stripe live secret/restricted key（`sk_live_` / `rk_live_`）、Anthropic API Key（`sk-ant-`）、OpenAI project key（`sk-proj-`）、GitHub Token（`ghp_` / `gho_` / `ghu_` / `ghs_` / `ghr_` / `github_pat_`）、GitLab Token（`glpat-`）、npm Token（`npm_`）、PyPI Token（`pypi-`）、Hugging Face Token（`hf_`）、Slack Token（`xoxb-` 等）、Slack / Discord Webhook URL 或私钥块开头 |
| `merge-conflicts` | error | 文本文件行首出现 Git 合并冲突标记（`<<<<<<< `、`||||||| `、`>>>>>>> `）时报告，精确到行号；`=======` 分隔行与行内文字不报，二进制文件跳过 |
| `stale-counts` | error | Markdown 中的 `<!-- repo-doctor:count N "glob" -->` 标记与 glob 实际匹配的文件数不一致时报告，精确到行号；支持多个 glob（并集去重）与 `**` 递归，代码块里的标记不算 |
| `workflow-permissions` | warning | `.github/workflows/` 下的 `*.yml` / `*.yaml` 没有声明 `permissions`（非注释行）时报告，提示补充顶层 `permissions` 块（如 `permissions: contents: read`） |
| `workflow-action-refs` | warning | `.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `uses:` 引用可变分支（`@main`、`@master`、`@HEAD`、`@latest` 或 `@refs/heads/...`）或缺少 `@ref` 时报告，精确到行号；本地 action（`./...`）、`docker://` 与含 `${{` 表达式的引用跳过；建议固定到 tag 或 commit SHA |
| `workflow-job-timeout` | warning | `.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `jobs:` 下的 job 没有设置 `timeout-minutes` 时报告，精确到 job 定义行号，提示 GitHub Actions 默认 360 分钟上限；注释行与步骤 `with:` 里的同名输入不算 |
| `workflow-paths` | warning | `.github/workflows/` 下的 `*.yml` / `*.yaml` 中 `paths:` 与 `paths-ignore:` 列表里的 glob 模式在仓库中匹配不到任何文件时报告，精确到模式所在行号；支持 `**` 递归与 `**/` 零层目录、单引号/双引号与行尾注释；行内 `paths: [...]` 写法跳过 |
| `workflow-deprecated-commands` | warning | `.github/workflows/` 下的 `*.yml` / `*.yaml` 中非注释行出现已弃用或已移除的工作流命令 `::set-output`、`::save-state`、`::set-env`、`::add-path` 时报告，精确到行号；建议改用 `$GITHUB_OUTPUT`、`$GITHUB_STATE`、`$GITHUB_ENV`、`$GITHUB_PATH`；支持 `ignore` 与 `disable` |
| `package-fields` | error / warning | 根目录 `package.json` 缺字段时报告：`name`、`version` 缺失或为空报 error，`description`、`license` 缺失报 warning，`scripts` 缺失或为空对象报 warning；无 `package.json`、无效 JSON 或非对象跳过 |
| `package-scripts` | warning | 根目录 `package.json` 的 `scripts` 中 `node` / `python` / `python3` / `bash` / `sh` / `bun` 命令引用的本地脚本文件不存在时报告；支持 `&&` / `||` / `;` 多命令，跳过 `--check` 等选项与 `-c` / `-e` / `-m` 内联代码或模块；无 `package.json`、无 `scripts` 或无效 JSON 跳过 |
| `large-files` | warning | 单个文件超过 `--max-file-mb` 阈值 |

### 示例

```text
$ python -m repo_doctor .
repo-doctor: C:\src\my-repo
summary: 1 error(s), 1 warning(s), 1 info, 3 total
[error] local-links README.md:12: broken local link: docs/setup.md
[warning] required-files .: no CI configuration found
[info] required-files .: missing CONTRIBUTING guide
```

需要贴进 issue 或 pull request 评论时，用 Markdown 表格输出：

```text
$ python -m repo_doctor . --format markdown
## repo-doctor report

- Root: `C:\src\my-repo`
- Summary: 1 error(s), 0 warning(s), 0 info, 1 total

| Severity | Check | Location | Message |
| --- | --- | --- | --- |
| error | local-links | `README.md:12` | broken local link: docs/setup.md |
```

在 CI 里当作门禁：

```yaml
- name: Repository health
  run: python -m repo_doctor . --exit-zero
```

把 `--exit-zero` 换成 `--format github` 或两者一起用，问题会以 Actions 注解的形式显示在日志里：

```yaml
- name: Repository health (annotations)
  run: python -m repo_doctor . --format github
```

只想在出现 error 时失败、把 warning 先当提示，用默认的 `--fail-on error`；想更严格地把 warning 也拦下来：

```yaml
- name: Repository health (strict)
  run: python -m repo_doctor . --fail-on warning
```

## 项目结构

```text
repo_doctor/
  checks.py     # 二十四类检查、Finding 数据结构、汇总与报告格式化
  config.py     # .repo-doctor.json 与 pyproject.toml 配置加载与校验
  cli.py        # argparse 命令行入口
  __main__.py   # python -m repo_doctor 入口
tests/
  test_checks.py
  test_cli.py
  test_config.py
```

## 开发与测试

```bash
python -m unittest discover -s tests -v
python -m repo_doctor .
```

路线图见 [ROADMAP.md](ROADMAP.md)，变更记录见 [CHANGELOG.md](CHANGELOG.md)。

### 发布到 PyPI

发布需要维护者本人的 PyPI API token（token 只放在本机环境变量或 `~/.pypirc`，不要写进仓库）：

```bash
python -m pip install --upgrade build twine
python -m build
twine upload dist/*
```

发布前确认 `pyproject.toml` 版本与 `CHANGELOG.md`、`ROADMAP.md`、`SECURITY.md` 的最新版本号一致，并在 GitHub 上创建同名 tag 与 Release。本地可以用 `python -m pip wheel . --no-deps -w dist` 验证打包产物包含 `repo_doctor` 包。

## 贡献

欢迎提 issue 或 pull request，详细约定见 [CONTRIBUTING.md](CONTRIBUTING.md)；安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。先在 issue 里说明想修的问题或想加的检查项，再附上对应测试。提交前请确保 `python -m unittest discover -s tests -v` 和 `python -m repo_doctor .` 都通过。

## 许可证

MIT，详见 [LICENSE](LICENSE)。

<!-- repo-stats:start -->
## 仓库数据

[![Stars](https://img.shields.io/github/stars/cgxchen123/repo-doctor?style=flat-square&label=Stars)](https://github.com/cgxchen123/repo-doctor/stargazers) [![Forks](https://img.shields.io/github/forks/cgxchen123/repo-doctor?style=flat-square&label=Forks)](https://github.com/cgxchen123/repo-doctor/forks) [![Watchers](https://img.shields.io/github/watchers/cgxchen123/repo-doctor?style=flat-square&label=Watchers)](https://github.com/cgxchen123/repo-doctor/watchers)

| 指标 | 数量 |
| --- | ---: |
| 收藏（Stars） | 0 |
| 关注（Watchers） | 0 |
| 复刻（Forks） | 0 |
| 最近 14 天浏览（独立访客） | 35（35） |
| 累计浏览 | 35 |
| 最近 14 天克隆（独立克隆） | 571（154） |
| 累计克隆 | 571 |

<sub>数据来自 GitHub Traffic API；最近 14 天由 GitHub 提供，累计值由每日自动记录。最后更新：2027-01-03</sub>
<!-- repo-stats:end -->

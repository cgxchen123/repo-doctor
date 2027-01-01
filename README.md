# repo-doctor

一个零依赖的仓库健康检查 CLI：用一条命令扫出 README 缺章节、缺 LICENSE、Markdown 本地链接失效、疑似密钥泄露和超大文件。

- 纯 Python 标准库，`pip install` 或直接 `python -m repo_doctor` 都能跑
- 5 类检查：必需文件、README 章节、本地链接、密钥模式、大文件
- 输出人类可读报告或 `--json`，可直接接进 CI 当门禁
- 扫描时自动跳过 `.git`、`node_modules`、`__pycache__`、`dist` 等目录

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
repo-doctor [path] [--json] [--max-file-mb N] [--exit-zero] [--version]
```

| 参数 | 说明 |
| --- | --- |
| `path` | 要检查的仓库目录，默认当前目录 `.` |
| `--json` | 输出 JSON（含 `root`、`summary`、`findings`） |
| `--max-file-mb` | 大文件阈值，单位 MiB，默认 `1.0`，必须大于 0 |
| `--exit-zero` | 即使发现 error 也返回退出码 0 |
| `--version` | 打印版本号 |

退出码：`0` 无 error，`1` 存在 error，`2` 参数或路径不合法。

### 检查项

| 检查 | 级别 | 说明 |
| --- | --- | --- |
| `required-files` | error / warning / info | 缺 README、LICENSE 报 error；缺 `.gitignore`、CI 配置报 warning；缺 CONTRIBUTING 报 info |
| `readme-sections` | warning | README 缺少「快速开始 / 用法 / 贡献 / 许可证」对应章节（中英文标题均可识别，围栏代码块里的标题不算） |
| `local-links` | error | Markdown 里指向本地文件的链接找不到目标，报告精确到行号；`http(s)`、`mailto`、`#锚点` 会跳过，围栏代码块与行内代码里的内容不算 |
| `secrets` | error | 文本文件中出现疑似 AWS Access Key、GitHub Token、Slack Token 或私钥块开头 |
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

在 CI 里当作门禁：

```yaml
- name: Repository health
  run: python -m repo_doctor . --exit-zero
```

## 项目结构

```text
repo_doctor/
  checks.py     # 五类检查、Finding 数据结构、汇总与报告格式化
  cli.py        # argparse 命令行入口
  __main__.py   # python -m repo_doctor 入口
tests/
  test_checks.py
  test_cli.py
```

## 开发与测试

```bash
python -m unittest discover -s tests -v
python -m repo_doctor .
```

路线图见 [ROADMAP.md](ROADMAP.md)，变更记录见 [CHANGELOG.md](CHANGELOG.md)。

## 贡献

欢迎提 issue 或 pull request，详细约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。先在 issue 里说明想修的问题或想加的检查项，再附上对应测试。提交前请确保 `python -m unittest discover -s tests -v` 和 `python -m repo_doctor .` 都通过。

## 许可证

MIT，详见 [LICENSE](LICENSE)。

# 贡献指南

感谢愿意改进 repo-doctor。提 issue 或 pull request 之前，请先看下面几条约定。

## 报告问题

- 说明复现步骤：在什么仓库结构上运行、执行的命令、期望输出与实际输出。
- 附上 `python -m repo_doctor <path> --json` 的输出（注意先去掉敏感路径）。

## 提交改动

1. 先开 issue 描述要修的问题或要加的检查项，避免重复劳动。
2. Fork 仓库并新建分支，代码保持纯标准库实现，不引入第三方运行时依赖。
3. 为新增或修改的行为补充单元测试（`tests/test_checks.py` 或 `tests/test_cli.py`）。
4. 本地确认以下两条命令都通过：

   ```bash
   python -m unittest discover -s tests -v
   python -m repo_doctor .
   ```

5. 提交 pull request，说明改动内容与验证结果。

## 代码风格

- 遵循仓库现有结构：检查逻辑放 `repo_doctor/checks.py`，命令行参数放 `repo_doctor/cli.py`。
- 新增检查项时，在 `run_all` 中注册并补上对应测试。
- 文档与注释使用简体中文，代码标识符使用英文。

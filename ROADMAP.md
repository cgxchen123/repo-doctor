# Roadmap

## 0.1.0（已完成）

- [x] 必需文件检查：README、LICENSE、`.gitignore`、CI 配置、CONTRIBUTING
- [x] README 章节检查：快速开始 / 用法 / 贡献 / 许可证（中英文标题）
- [x] Markdown 本地链接检查（精确到行号）
- [x] 密钥模式扫描（AWS Access Key、GitHub Token、Slack Token、私钥块）
- [x] 大文件检查（可配置阈值）
- [x] 文本报告与 `--json` 输出，退出码 0 / 1 / 2
- [x] 单元测试与 GitHub Actions CI

## 下一步

- [ ] 支持 `.repo-doctor.toml` 配置文件，允许忽略指定路径或关闭某类检查
- [ ] 支持 `--format markdown`，方便直接贴进 issue 或 PR 评论
- [ ] 增加 README 中过期数字检查（如「N 篇文章」与实际文件数不一致）
- [ ] 扫描 `.git` 之外的自定义忽略目录
- [ ] 发布到 PyPI，提供 `pipx install repo-doctor`

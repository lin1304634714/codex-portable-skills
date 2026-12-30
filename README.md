# Codex Portable Skills

9 个可跨项目使用的 Codex 技能，提供中文入口、离线安装和可审查的上游更新。每个目录都可以独立安装。技能使用 `portable-` 前缀，避免与同名的本地技能混淆。

本仓库独立维护，参考 [cursor/plugins](https://github.com/cursor/plugins) 的开发工作流。Codex 适配层和上游原文分开存放。无需 Cursor 客户端、专用 SDK 或常驻服务。

## 快速开始

使用 Python 3.10 或更新版本，仅依赖标准库。通过 Git 更新时还需要 Git。Windows 可将下列命令中的 `python` 换成 `py -3`，macOS 和 Linux 可换成 `python3`。

```sh
git clone https://github.com/lin1304634714/codex-portable-skills.git
cd codex-portable-skills
python manage.py check
python manage.py install
```

默认安装至 `$CODEX_HOME/skills`，未设置时为 `~/.codex/skills`。也可下载 ZIP 并解压，在包含 `manage.py` 的目录执行最后两条命令。安装不会联网。

只想在单个项目使用时，选择下面的项目级安装方式。把路径换成目标项目的位置，避免同时在用户目录和项目目录安装同一套技能。

```sh
python manage.py install --dest "../my-project/.agents/skills"
```

在 Codex 下一轮对话中输入 `$` 搜索 `portable-`。例如「用 $portable-verify-this 核实修改前后的响应时间」。

## 技能目录

| 技能 | 用途 | 触发方式 |
| --- | --- | --- |
| [portable-cli-for-agents](skills/portable-cli-for-agents/SKILL.md) | 设计非交互参数、输出和退出码 | 按任务或手动 |
| [portable-verify-this](skills/portable-verify-this/SKILL.md) | 用可重复实验核验声明 | 按任务或手动 |
| [portable-run-smoke-tests](skills/portable-run-smoke-tests/SKILL.md) | 发现当前项目的冒烟测试并复测 | 按任务或手动 |
| [portable-check-compiler-errors](skills/portable-check-compiler-errors/SKILL.md) | 诊断构建、类型和链接失败 | 按任务或手动 |
| [portable-check-agent-compatibility](skills/portable-check-agent-compatibility/SKILL.md) | 核对启动、验证路径和文档 | 按任务或手动 |
| [portable-docs-canvas](skills/portable-docs-canvas/SKILL.md) | 制作 Markdown、Mermaid 或本地交互文档 | 按任务或手动 |
| [portable-thermo-nuclear-code-quality-review](skills/portable-thermo-nuclear-code-quality-review/SKILL.md) | 深度代码审查 | 手动 |
| [portable-fix-ci](skills/portable-fix-ci/SKILL.md) | 根据失败记录定位并修复 CI 问题 | 手动 |
| [portable-continual-learning](skills/portable-continual-learning/SKILL.md) | 根据指定材料维护项目经验 | 手动 |

## 获取本仓库发布的适配更新

使用 Git 克隆的用户可以直接更新并同步已管理的副本。项目级安装请继续附加相同的 `--dest` 参数。

```sh
git pull --ff-only
python manage.py check
python manage.py install --upgrade
```

安装器只处理清单中的 9 个目录。重复安装相同内容不写入。已有同名目录、额外文件或用户修改会阻止覆盖。需要保留定制时，建议先将定制的技能复制为其他名称，并同步更改其目录名、元数据和提示词。

## 从 Cursor 母仓库同步最新提交

维护者可以单独刷新上游资料，不需要等待本仓库的新版本。

1. 执行 `python manage.py update`。工具读取母仓库默认分支 HEAD，列出变动的参考文档、提交号和比较链接。相同版本直接结束，预览不会改动工作树。
2. 查看上游差异。确认后执行工具打印的 `python manage.py update --apply <完整提交号>`。若 HEAD 再次移动，需要重新预览。
3. 执行 `git diff`、`python manage.py check` 和 `python -m unittest -v test_manage`。涉及新宿主能力或行为改变时，人工复核对应适配说明。
4. 使用 `python manage.py install --upgrade` 更新安装副本。工具不会提交、推送或发布。

同步仅取 9 份技能说明和 5 份助手参考文档，校验五个来源的许可。来源和 SHA-256 见 [upstream.lock.json](upstream.lock.json)。同步不会执行上游脚本、安装钩子、扫描其他项目或覆盖本地的 `SKILL.md` 和 `agents/openai.yaml`。上游新增插件、脚本或其他文件不自动纳入。摘要用于检测变动，不是独立签名。

## 目录与来源

- `skills/portable-*/SKILL.md` 保存面向 Codex 的工作步骤。
- `agents/openai.yaml` 定义界面名称、示例提示词和手动调用策略。
- `references/` 保存上游英文原文。涉及原宿主的命令和目录仅作方法参考。

上游文档来自 `cursor-team-kit`、`cli-for-agent`、`agent-compatibility`、`continual-learning` 和 `docs-canvas`。保留 Cursor 的 [MIT 许可及版权声明](LICENSE)。安装器也会将该许可复制到每个技能目录。

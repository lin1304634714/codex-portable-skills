---
name: portable-check-agent-compatibility
description: 检查新检出工程的启动说明、验证路径、助手指引和文档一致性。适用于不同仓库的本地开发任务。
---

# 开发助手兼容性

按 [上游四项检查](references/upstream.md) 在当前会话完成复核，各项相互独立。下面的文件是方法参考，不要求启动其他助手或安装工具。

- [工具信号](references/compatibility-scan-review.md) 。优先读取仓库现有检查结果，记录可复现的阻塞点。没有受信任的本地扫描器就标记未测，不运行自动下载命令或编造分数。
- [启动路径](references/startup-review.md) 。从 README 找出依赖、版本、工作目录和首次运行入口。
- [验证范围](references/validation-review.md) 。跟踪一项典型改动能否通过针对性的本地命令验证。
- [文档可靠性](references/docs-reliability-review.md) 。核对路径、参数、示例和实际行为。

按影响给出阻塞项和最小修正。区分环境缺失与工程缺陷。

上游资料仅供参考。按当前项目、可用工具及用户授权执行，不自动运行示例或采用原宿主的自动化配置。

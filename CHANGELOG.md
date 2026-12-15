# Loopback Next 更新记录

## 2.0.1 · 2026-12-16

- 项目更名为 Loopback Next，更新窗口标题、Windows 产品名称与版本信息、文档和深浅色截图。
- 单文件程序现为 `LoopbackNext-x64.exe`，源码启动入口为 `LoopbackNext.pyw`。保留原 Python 模块名、兼容命令和备份路径。
- 现有 Windows 环回豁免无需迁移。

## 2.0.0 · 2026-12-16

- 用 Python、Tk 和 Windows 原生接口重写桌面程序，保留筛选、勾选、保存、刷新与未保存提示。
- 提供 Windows x64 单文件 EXE 和 SHA-256 校验值，无需安装 Python。启动时自动申请管理员权限。
- 支持 Windows 11 应用深浅色自动切换和只读检查。
- 支持按名称、包系列名和 SID 搜索，合并重复容器，展示未匹配的豁免。
- 保存前合并最新配置并备份，检测冲突并验证回读结果。
- 增加自动测试、单文件构建脚本、操作与恢复文档。版本验证范围见[项目说明](readme.md)。

## 1.0.0.1 · 历史版本

原 C# / WPF 工程基于 .NET Framework 4.5，保留在 `Loopback/`。

# Windows 环回豁免管理器

Windows Loopback Exemption Manager 用于管理 AppContainer 应用向本机服务发起连接的豁免，例如调试 UWP 应用访问本地 HTTP 服务。它只管理出站环回豁免，不设置系统代理，也不开放入站端口。

Python 版使用标准库 `tkinter` 和 `ctypes`，直接调用 Windows Network Isolation 接口。界面跟随 Windows 的应用颜色模式，运行中切换深浅色无需重启。

**[下载 Windows x64 单文件 EXE](https://github.com/Alano-ai/Windows-Loopback-Exemption-Manager/releases/latest/download/LoopbackManager-x64.exe)** · [版本说明与 SHA-256](https://github.com/Alano-ai/Windows-Loopback-Exemption-Manager/releases/latest)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/manager-dark.png">
  <img src="docs/manager.png" alt="环回豁免管理器，示例数据中有一项待保存更改">
</picture>

[深色界面](docs/manager-dark.png) · [浅色界面](docs/manager.png) · [开发与验收](CONTRIBUTING.md) · [安全与恢复](SECURITY.md) · [更新记录](CHANGELOG.md)

## 启动

- **单文件版**　下载 `LoopbackManager-x64.exe` 并双击运行。无需安装 Python，也无需解压或复制依赖目录。EXE 未签名，建议先[核对 SHA-256](SECURITY.md)。
- **源码版**　安装带 Tcl/Tk 的 CPython 3.11 或更高版本，在项目根目录运行下方命令，或双击 `LoopbackManager.pyw`。运行无需安装第三方包。

```powershell
python -m loopback_manager
```

从普通桌面启动时会自动申请管理员权限。按 Windows 的 UAC 提示确认即可，取消后程序不会打开。已取得管理员权限时会直接进入主界面。启动、搜索和刷新都只读取配置。

源码用户可在管理员终端运行以下命令检查读取能力。源码的 `--check` 不主动提权，单文件 EXE 的 `--check` 仍遵循 Windows 管理员权限清单。

```powershell
python -m loopback_manager --check
```

成功时输出应用和系统豁免数量，退出码为 `0`。拒绝访问返回 `5`，其他启动或读取错误返回 `1`。无控制台的 EXE 只返回退出码。

## 管理豁免

1. 按 `Ctrl+F` 搜索应用名称、包系列名或 SID。点击行后可从底部复制 SID。
2. 点击“豁免”列或选中行后按空格切换。再次切换可撤销。浅黄或深琥珀色表示待保存，顶部计数包含筛选隐藏的更改。
3. “仅显示已勾选”按当前选择筛选。取消勾选后该行会暂时消失，关闭筛选即可再次查看。
4. 按 `Ctrl+S` 或点击“保存更改”，核对完整清单后确认。程序合并最新配置，写入前自动备份，写入后重新读取验证。
5. 按 `F5` 刷新，或在管理员终端用 `CheckNetIsolation.exe LoopbackExempt -s` 独立核对。刷新和退出前会提示放弃未保存的更改。

**未匹配应用** 表示系统豁免中有该 SID，但当前应用列表没有对应记录。它不一定已失效。除非明确取消勾选并确认保存，否则该豁免会保留。只为确实需要访问本机服务的应用添加豁免，调试结束后及时撤销。

## Windows 11 兼容范围

以 [Microsoft Windows 11 发布信息](https://learn.microsoft.com/zh-cn/windows/release-health/windows11-release-information) 中的 26H2 为当前适配目标。程序按系统接口工作，不依赖构建号白名单或命令行输出的语言。

| 环境 | 验证状态 |
| --- | --- |
| Windows 11 24H2 x64，构建 26100.9725 | Python 3.14.11、Tk 9.0.4、源码及单文件 EXE 管理员只读检查通过，已与系统工具核对 SID 集合 |
| Windows 11 25H2、26H1、26H2 | 尚未在这些版本的实机验证，见[验收步骤](CONTRIBUTING.md) |
| 写入及恢复 | 自动测试使用模拟配置验证，不更改测试机的真实豁免 |

## 常见问题

- **读取失败**　先确认使用管理员权限并运行 `--check`。若系统工具也失败，请保留错误码，检查设备管理策略和 Windows 防火墙服务状态。
- **找不到应用**　尝试启动目标应用后刷新，或按包系列名搜索。列表来自 Windows 已创建的 AppContainer，普通桌面应用可能不在其中。
- **提示配置变化或保存未确认**　先核对系统现状，避免同时使用多个管理工具。备份在 `%LOCALAPPDATA%\LoopbackManager\Backups`，详见[恢复流程](SECURITY.md)。

## 项目来源

原项目由 Tiago Andrade e Silva 开发，2017 年从 CodePlex 迁移。感谢 [Eric Lawrence](https://stackoverflow.com/users/126229/ericlaw) 对原生接口调用的帮助。[原 C# / WPF 项目](Loopback/)和[历史截图](loopbackSampleExecution.png)保留供参考。Python 版打包沿用原图标。

# Loopback Next · Windows 环回豁免管理器

[English](readme.md) · 简体中文

**[下载 Loopback Next · Windows x64](https://github.com/Alano-ai/Loopback-Next/releases/latest/download/LoopbackNext-x64.exe)**　[版本说明与 SHA-256](https://github.com/Alano-ai/Loopback-Next/releases/latest)　[更新记录](CHANGELOG.md)

Loopback Next 是 Windows Loopback Exemption Manager 的 Python 重写版。调试 UWP 应用时，如果应用受 AppContainer 网络隔离限制，无法访问本机的 HTTP 服务或代理，可以用它为指定应用添加出站环回豁免。程序不会设置系统代理或开放入站端口。

单文件运行，无需安装 Python。界面自动跟随 Windows 显示语言和深浅色设置。保存前可核对完整变更清单，程序会自动备份并在写入后验证结果。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/manager-dark.png">
  <img src="docs/manager.png" alt="Loopback Next 示例，已为代码编辑器勾选环回豁免，等待保存">
</picture>

[深色界面](docs/manager-dark.png) · [浅色界面](docs/manager.png) · [开发与验收](CONTRIBUTING.md) · [安全与恢复](SECURITY.md)

## 下载与升级

1. 从[发布页](https://github.com/Alano-ai/Loopback-Next/releases/latest)下载 `LoopbackNext-x64.exe`。EXE 未签名，建议先[核对 SHA-256](SECURITY.md)。
2. 双击运行。Windows 会按系统策略请求管理员权限，确认后进入主界面。取消授权后程序退出。
3. 搜索目标应用，勾选“豁免”，点击“保存更改”并确认。调试结束后取消勾选并再次保存。

**从 v2.0.x 升级**　关闭旧版后直接运行新版。Windows 中已保存的豁免继续生效，备份仍在 `%LOCALAPPDATA%\LoopbackManager\Backups`，无需迁移。

## 语言与外观

Windows 显示语言为中文时使用简体中文，其他语言使用英文。程序读取当前用户的显示语言，不受地区格式或输入法影响。Windows 报告语言变化后，界面自动更新，保留搜索条件、选中行和待保存的更改。已经打开的确认框会在关闭前保持原语言。

应用名称、系统错误和管理员授权提示由 Windows 提供，语言可能与程序界面不同。

## 管理豁免

1. 按 `Ctrl+F` 搜索应用名称、包系列名或 SID。点击行后可从底部复制 SID。
2. 点击“豁免”列或选中行后按空格切换。再次切换可撤销。浅黄或深琥珀色表示待保存，顶部计数包含筛选隐藏的更改。
3. “仅显示已勾选”按当前选择筛选。取消勾选后该行会暂时消失，关闭筛选即可再次查看。
4. 按 `Ctrl+S` 或点击“保存更改”，核对完整清单后确认。程序合并最新配置，写入前自动备份，写入后重新读取验证。
5. 按 `F5` 刷新，或在管理员终端用 `CheckNetIsolation.exe LoopbackExempt -s` 独立核对。刷新和退出前会提示放弃未保存的更改。

**未匹配应用** 表示系统豁免中有该 SID，但当前应用列表没有对应记录。它不一定已失效。除非明确取消勾选并确认保存，否则该豁免会保留。只为确实需要访问本机服务的应用添加豁免，调试结束后及时撤销。

## 从源码运行

使用包含 Tcl/Tk 的 CPython 3.11 或更新版本。程序通过标准库 `ctypes` 调用 Windows Network Isolation 接口，无需安装第三方运行依赖。在项目根目录双击 `LoopbackNext.pyw` 或运行以下命令。

```powershell
python -m loopback_manager
```

在管理员终端运行 `python -m loopback_manager --check` 可只读检查界面和系统接口。成功时输出应用及豁免数量，退出码为 `0`。拒绝访问返回 `5`，其他启动或读取错误返回 `1`。源码自检不主动提权，EXE 自检仍需管理员权限且只返回退出码。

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

## 许可与项目来源

Loopback Next 整个项目沿用[原 CodePlex 项目的许可协议](https://codeplexarchive.org/projecttab/license/loopback/)，采用 [Microsoft Public License（MS-PL）](LICENSE)。分发源码时应保留原有声明并附上完整协议，二进制分发条款也需符合 MS-PL。第三方组件保留各自的许可条款。

[原项目](https://github.com/tiagonmas/Windows-Loopback-Exemption-Manager)由 Tiago Andrade e Silva 开发，2017 年从 CodePlex 迁移。感谢 [Eric Lawrence](https://stackoverflow.com/users/126229/ericlaw) 对原生接口调用的帮助。本仓库保留[原 C# / WPF 工程](Loopback/)和[历史截图](loopbackSampleExecution.png)供参考。Loopback Next 沿用原图标。

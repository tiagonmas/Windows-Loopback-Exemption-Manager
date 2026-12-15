# 安全与恢复

环回豁免会允许相关 AppContainer 向本机服务发送网络流量。请核对容器名与 SID，仅为需要调试的应用启用。不要向来历不明的 EXE 或脚本授予管理员权限。

## 运行前核对

单文件 EXE 未签名，启动时自动请求管理员权限。请从[本仓库的发布页](https://github.com/Alano-ai/Windows-Loopback-Exemption-Manager/releases)下载，在文件所在目录运行下方命令。结果应与该版本发布页的 SHA-256 一致。

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\LoopbackManager-x64.exe
```

[PyInstaller 单文件模式](https://pyinstaller.org/en/stable/operating-mode.html#how-the-one-file-program-works)在运行时会临时解包。为降低管理员进程从可写临时目录加载依赖的风险，本项目将解包位置指定为 `%ProgramFiles%` 下的临时子目录，正常退出时清理。请保留系统默认目录权限。若组织策略禁止在该位置解包，可使用可信源码运行。

## 保存与备份

- 启动、筛选、刷新和 `--check` 都不修改豁免。只有在确认保存且目标配置发生变化时才写入。
- 写入前在执行程序的用户目录 `%LOCALAPPDATA%\LoopbackManager\Backups` 创建以 UTC 时间命名的 JSON。`exemptions` 保存原 SID 和属性值。文件不含应用名称，SID 仍可能暴露软件信息，请勿公开。备份由用户自行保留或清理。
- 备份失败、备份期间发现外部修改时会停止写入。写入失败或回读不符时不会自动覆盖或回滚，待保存项仍保留。Windows 接口在最后一次检查和实际写入之间存在短暂竞争窗口。

## 核对与恢复

1. 停止继续保存。在管理员终端运行 `CheckNetIsolation.exe LoopbackExempt -s`，核对当前状态。
2. 打开备份目录，按 UTC 时间选择出错操作前的 JSON，检查 `exemptions` 各键。确认变更时间，避免撤销他人的新配置。
3. 仍在列表中的应用可以按 SID 搜索。重新勾选误删项，取消误加项，确认后保存并刷新。若删除的是未匹配项，界面可能已没有对应行。确认 SID 归属后，可在管理员 PowerShell 中使用系统工具恢复单项。

```powershell
$sid = Read-Host '输入已核对的原豁免 SID'
CheckNetIsolation.exe LoopbackExempt -a "-p=$sid"
CheckNetIsolation.exe LoopbackExempt -s
```

系统工具按 SID 恢复豁免资格。若备份中包含非零属性、目标应用不可用或设备受组织策略管理，请与设备管理员核对。不要直接把旧备份作为整个系统的当前列表写回。

## 报告问题

提供 Windows 版本、构建号、架构、操作步骤和错误码。请去除 SID、用户名、私有路径和应用清单。涉及安全影响的细节优先通过仓库支持的私密报告渠道提交。

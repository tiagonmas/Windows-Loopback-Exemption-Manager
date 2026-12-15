# Loopback Next 开发与验收

## 运行和测试

在 Windows 上使用包含 Tcl/Tk 的 CPython 3.11+。从仓库根目录运行。单元测试只用标准库，无需管理员权限。

```powershell
python -m unittest discover -v
python -m loopback_manager
```

`tests/test_model.py` 使用内存配置和临时备份目录。`tests/test_windows.py` 在 Windows 上检查结构体布局和真实 SID 转换，写入函数始终由模拟对象替代。`tests/test_gui.py` 使用 Tk 窗口和虚构数据。非 Windows 环境会跳过系统及界面测试。

## 打包和代码检查

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe tools\build.py
```

使用目标架构的 Python 构建。以 x64 为例，脚本生成 `dist\LoopbackNext-x64.exe` 和 `dist\LoopbackNext-x64.exe.sha256`，分发时只需 EXE。Windows 文件属性中的版本号来自 `pyproject.toml`。脚本检查 Windows 清单中的 `requireAdministrator` 和 `uiAccess=false`，并检查内嵌的 Python 运行库和 Tkinter。构建本身无需提权。运行验收需另行执行。

也可在虚拟环境中运行 `python -m pip install .`，安装后的图形入口为 `loopback-next`。旧命令 `loopback-manager` 仍可用。已通过 pip 安装 v2.0.0 的用户，请先在同一环境卸载旧包 `windows-loopback-exemption-manager`，避免两个发行包共用同一模块目录。

## 实现边界

- `loopback_manager/windows.py` 固定从系统目录加载 DLL，按指针宽度定义 [INET_FIREWALL_APP_CONTAINER](https://learn.microsoft.com/windows/win32/api/netfw/ns-netfw-inet_firewall_app_container)。[枚举](https://learn.microsoft.com/windows/win32/api/netfw/nf-netfw-networkisolationenumappcontainers)时无需计算二进制列表，标志传 `0`。读取显示名时尝试 [SHLoadIndirectString](https://learn.microsoft.com/windows/win32/api/shlwapi/nf-shlwapi-shloadindirectstring)，失败后回退到容器名或 SID。
- 枚举结果用 `NetworkIsolationFreeAppContainers` 释放。[读取配置](https://learn.microsoft.com/windows/win32/api/netfw/nf-netfw-networkisolationgetappcontainerconfig)返回的各 SID 与数组用 `HeapFree` 释放，转换 SID 时分配的内存用 `LocalFree` 释放。
- `model.py` 按 SID 去重，独立维护待保存项。[写入接口](https://learn.microsoft.com/windows/win32/api/netfw/nf-netfw-networkisolationsetappcontainerconfig)接收整个列表。保存时重新读取并合并差异，备份后再次比较，写入后回读。不能保证跨进程原子更新。
- 单文件 EXE 由 Windows 在启动前处理权限申请。`__main__.py` 在源码模式下通过 `runas` 请求权限，取消后退出，`--check` 跳过此步骤。
- `gui.py` 负责窗口和确认流程。`theme.py` 每 1.5 秒只读检查当前用户的 `AppsUseLightTheme` 偏好，变化时更新样式和[窗口标题栏](https://learn.microsoft.com/windows/apps/desktop/modernize/ui/apply-windows-themes)，不会重新加载豁免。偏好不可读时回退到浅色。
- `i18n.py` 使用 [GetUserDefaultUILanguage](https://learn.microsoft.com/windows/win32/api/winnls/nf-winnls-getuserdefaultuilanguage) 识别显示语言。新增文案时同时更新英文和简体中文，确保格式占位符一致。通过 `python -m unittest tests.test_i18n tests.test_gui` 验证翻译和切换行为。
- 发布前检查仓库中的 [MS-PL](LICENSE) 全文。构建脚本会校验 EXE 中包含相同的许可文本。

## Windows 11 验收

在目标版本分别记录 `winver` 版本、构建号、架构、Python 和 Tk 版本。按以下步骤验证 24H2、25H2、26H1 和 26H2。不可用的环境标注为未测。

1. 将 EXE 单独复制到空目录。从启用 UAC 的普通桌面双击，确认在主界面出现前申请权限。取消后应退出，重新启动并授权后应直接进入主界面。管理员终端运行 `python -m loopback_manager --check`，然后用下方命令验证 EXE，退出码均应为 `0`。
2. 在管理员终端运行 `CheckNetIsolation.exe LoopbackExempt -s`，逐项比对 SID，包括未匹配项。不要在问题报告中公开完整结果。
3. 搜索并勾选一项，切换 Windows 设置中的应用颜色，核对标题栏、表格、确认窗口、滚动条和文字对比度。筛选、选择及未保存状态应保留。取消保存，刷新时选择放弃。
4. 仅在已授权的隔离测试机，记录初始配置，为测试应用添加豁免，检查备份、重新打开的状态及系统工具结果。撤销该项后再次比对初始 SID 集合。验证写入期间避免其他管理器同时运行。

```powershell
$process = Start-Process -FilePath .\dist\LoopbackNext-x64.exe -ArgumentList '--check' -WindowStyle Hidden -Wait -PassThru
$process.ExitCode
```

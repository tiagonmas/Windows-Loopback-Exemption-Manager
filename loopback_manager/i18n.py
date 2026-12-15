"""Select the UI language independently of the regional number/date format."""

import ctypes
import sys


def system_language() -> str:
    if sys.platform == "win32":
        try:
            get_language = ctypes.WinDLL("kernel32", winmode=0x800).GetUserDefaultUILanguage
            get_language.restype = ctypes.c_ushort
            # PRIMARYLANGID occupies the low ten bits of a Windows LANGID.
            if get_language() & 0x3FF == 0x04:
                return "zh"
        except (AttributeError, OSError):
            pass
    return "en"


language = system_language()

# English and Simplified Chinese. Keep placeholders identical in both translations.
MESSAGES = {
    "title": ("Loopback Next · AppContainer Exemptions", "Loopback Next · 环回豁免管理器"),
    "cancel": ("Cancel", "取消"),
    "close": ("Close", "关闭"),
    "loading": ("Reading system settings…", "正在读取系统配置…"),
    "save": ("Save changes", "保存更改"),
    "refresh": ("Refresh", "刷新"),
    "search": ("Search", "搜索"),
    "only_checked": ("Checked only", "仅显示已勾选"),
    "state": ("Exempt", "豁免"),
    "name": ("App name", "应用名称"),
    "family": ("Container / package family name", "容器名称 / 包系列名"),
    "checked": ("☑ Yes", "☑ 已选"),
    "pending": ("Unsaved changes", "更改尚未保存"),
    "clean": ("No pending changes", "无待保存更改"),
    "counts": (
        "{shown} shown    {enabled} checked    {changed} pending",
        "显示 {shown} 项    已勾选 {enabled} 项    待保存 {changed} 项",
    ),
    "quit_prompt": ("Discard unsaved changes and exit?", "有未保存的更改，确定放弃并退出吗？"),
    "quit_confirm": ("Discard and exit", "放弃并退出"),
    "refresh_prompt": (
        "Discard unsaved changes and refresh?",
        "有未保存的更改，确定放弃并刷新吗？",
    ),
    "refresh_confirm": ("Discard and refresh", "放弃并刷新"),
    "read_failed": ("Could not read exemptions", "读取失败"),
    "retry": ("Read failed. Try again.", "读取失败，请重试"),
    "hint": ("Click Exempt or press Space to toggle", "点击豁免列或按空格切换"),
    "review": ("Review changes", "确认更改"),
    "summary": (
        (
            "Add {added} and remove {removed}, including changes hidden by filters.\n"
            "Exempt apps can connect to services on this PC. Save these changes?"
        ),
        (
            "新增 {added} 项，移除 {removed} 项，包括筛选隐藏的更改。\n"
            "豁免允许应用访问本机网络服务。确认保存吗？"
        ),
    ),
    "add": ("Add", "新增"),
    "remove": ("Remove", "移除"),
    "unverified": ("Save not verified", "保存未确认"),
    "review_failed": ("Check the current exemptions", "保存未确认，请核对"),
    "saved": ("Backup created and changes verified", "已备份并验证更改"),
    "unchanged": ("Already up to date", "系统已是目标状态"),
    "unmatched": ("Unmatched app", "未匹配应用"),
    "unknown": ("Unknown app", "未知应用"),
    "empty_sid": ("Windows returned an empty SID.", "Windows 返回了空 SID。"),
    "conflict": (
        "Settings changed during backup. Nothing was written. Refresh and try again.",
        "备份期间系统配置发生变化，已停止写入。请刷新后重试。",
    ),
    "mismatch": (
        (
            "The saved settings differ from your changes. Refresh to review them.\n"
            "Backup saved to {path}"
        ),
        "写入后回读不一致，请刷新核对。\n写入前备份位于 {path}",
    ),
    "tk_failed": ("Could not start Tcl/Tk.\n{error}", "无法启动 Tcl/Tk 界面。\n{error}"),
    "check_result": (
        "Apps: {apps}    System exemptions: {exemptions}",
        "应用 {apps} 项，系统豁免 {exemptions} 项。",
    ),
    "denied": (
        "Access denied. Run the check in an administrator terminal.",
        "访问被拒绝，请使用管理员终端重试。",
    ),
    "check_help": (
        "Check the UI and system APIs without making changes. Print totals.",
        "只读检查界面和系统接口，输出统计",
    ),
    "windows_required": ("This tool requires Windows.", "本工具需要 Windows。"),
    "admin_required": (
        "Administrator access is required. Restart the app.",
        "Windows 未授予所需的管理员权限。请重新启动程序。",
    ),
    "tk_missing": (
        "Check that your Python installation includes Tcl/Tk and tkinter.",
        "请检查 Python 是否包含 Tcl/Tk 和 tkinter。",
    ),
}


def tr(key: str, **values) -> str:
    return MESSAGES[key][1 if language == "zh" else 0].format(**values)

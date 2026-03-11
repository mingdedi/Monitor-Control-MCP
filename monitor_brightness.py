"""
Windows 显示器亮度控制模块
通过 DDC/CI 协议控制显示器亮度

依赖：仅 Windows 系统，需要 dxva2.dll
"""

import ctypes
import ctypes.wintypes
import sys
from typing import Optional

# --- Windows API 常量与结构体定义 ---

class PHYSICAL_MONITOR(ctypes.Structure):
    _fields_ = [
        ("hPhysicalMonitor", ctypes.wintypes.HANDLE),
        ("szPhysicalMonitorDescription", ctypes.c_wchar * 128),
    ]


class MonitorController:
    """显示器控制器，管理物理显示器句柄的生命周期"""
    
    def __init__(self):
        self.monitors = []
        self._loaded = False
        
    def load_dll(self) -> bool:
        """加载 dxva2.dll"""
        if self._loaded:
            return True
            
        try:
            self.dxva2 = ctypes.windll.dxva2
            self._setup_functions()
            self._loaded = True
            return True
        except OSError as e:
            print(f"错误：无法加载 dxva2.dll。请确保在 Windows 系统上运行。详情：{e}")
            return False
    
    def _setup_functions(self):
        """设置 Windows API 函数原型"""
        dxva2 = self.dxva2
        
        # GetNumberOfPhysicalMonitorsFromHMONITOR
        self.GetNumberOfPhysicalMonitorsFromHMONITOR = dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR
        self.GetNumberOfPhysicalMonitorsFromHMONITOR.argtypes = [
            ctypes.wintypes.HMONITOR, 
            ctypes.POINTER(ctypes.wintypes.DWORD)
        ]
        self.GetNumberOfPhysicalMonitorsFromHMONITOR.restype = ctypes.wintypes.BOOL
        
        # GetPhysicalMonitorsFromHMONITOR
        self.GetPhysicalMonitorsFromHMONITOR = dxva2.GetPhysicalMonitorsFromHMONITOR
        self.GetPhysicalMonitorsFromHMONITOR.argtypes = [
            ctypes.wintypes.HMONITOR, 
            ctypes.wintypes.DWORD, 
            ctypes.POINTER(PHYSICAL_MONITOR)
        ]
        self.GetPhysicalMonitorsFromHMONITOR.restype = ctypes.wintypes.BOOL
        
        # GetMonitorBrightness
        self.GetMonitorBrightness = dxva2.GetMonitorBrightness
        self.GetMonitorBrightness.argtypes = [
            ctypes.wintypes.HANDLE, 
            ctypes.POINTER(ctypes.wintypes.DWORD), 
            ctypes.POINTER(ctypes.wintypes.DWORD), 
            ctypes.POINTER(ctypes.wintypes.DWORD)
        ]
        self.GetMonitorBrightness.restype = ctypes.wintypes.BOOL
        
        # SetMonitorBrightness
        self.SetMonitorBrightness = dxva2.SetMonitorBrightness
        self.SetMonitorBrightness.argtypes = [
            ctypes.wintypes.HANDLE, 
            ctypes.wintypes.DWORD
        ]
        self.SetMonitorBrightness.restype = ctypes.wintypes.BOOL
        
        # DestroyPhysicalMonitors
        self.DestroyPhysicalMonitors = dxva2.DestroyPhysicalMonitors
        self.DestroyPhysicalMonitors.argtypes = [
            ctypes.wintypes.DWORD, 
            ctypes.POINTER(PHYSICAL_MONITOR)
        ]
        self.DestroyPhysicalMonitors.restype = ctypes.wintypes.BOOL
    
    def get_monitor_handles(self) -> list:
        """获取所有物理显示器的句柄和描述"""
        if not self._loaded and not self.load_dll():
            return []
            
        self.monitors = []
        
        def callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
            num_monitors = ctypes.wintypes.DWORD()
            if not self.GetNumberOfPhysicalMonitorsFromHMONITOR(hMonitor, ctypes.byref(num_monitors)):
                return True
            count = num_monitors.value
            if count == 0:
                return True
            local_array = (PHYSICAL_MONITOR * count)()
            if self.GetPhysicalMonitorsFromHMONITOR(hMonitor, count, local_array):
                for i in range(count):
                    self.monitors.append({
                        "handle": local_array[i].hPhysicalMonitor,
                        "description": local_array[i].szPhysicalMonitorDescription,
                    })
            return True
        
        MONITORENUMPROC = ctypes.WINFUNCTYPE(
            ctypes.wintypes.BOOL,
            ctypes.wintypes.HMONITOR,
            ctypes.wintypes.HDC,
            ctypes.POINTER(ctypes.wintypes.RECT),
            ctypes.wintypes.LPARAM
        )
        callback_func = MONITORENUMPROC(callback)
        ctypes.windll.user32.EnumDisplayMonitors(None, None, callback_func, 0)
        return self.monitors
    
    def set_brightness_for_monitor(self, handle, target_brightness: int) -> tuple:
        """设置指定显示器的亮度"""
        min_bright = ctypes.wintypes.DWORD()
        cur_bright = ctypes.wintypes.DWORD()
        max_bright = ctypes.wintypes.DWORD()
        
        if not self.GetMonitorBrightness(handle, ctypes.byref(min_bright), 
                                          ctypes.byref(cur_bright), 
                                          ctypes.byref(max_bright)):
            err = ctypes.get_last_error()
            return False, f"获取亮度信息失败 (Error Code: {err})"
        
        actual_target = max(min_bright.value, min(max_bright.value, target_brightness))
        
        if self.SetMonitorBrightness(handle, actual_target):
            return True, f"亮度已设置为 {actual_target} (范围：{min_bright.value}-{max_bright.value})"
        else:
            err = ctypes.get_last_error()
            return False, f"设置亮度失败 (Error Code: {err})"
    
    def get_current_brightness(self, handle):
        """获取当前亮度"""
        min_bright = ctypes.wintypes.DWORD()
        cur_bright = ctypes.wintypes.DWORD()
        max_bright = ctypes.wintypes.DWORD()
        
        if self.GetMonitorBrightness(handle, ctypes.byref(min_bright), 
                                      ctypes.byref(cur_bright), 
                                      ctypes.byref(max_bright)):
            return cur_bright.value, min_bright.value, max_bright.value
        return None, None, None
    
    def cleanup_monitors(self, monitors: list):
        """销毁物理显示器句柄，防止资源泄漏"""
        if not self._loaded:
            return
            
        # 由于不再使用数组引用，直接销毁每个句柄
        for mon in monitors:
            try:
                # 创建单个元素的数组来销毁
                single_array = (PHYSICAL_MONITOR * 1)()
                single_array[0].hPhysicalMonitor = mon["handle"]
                single_array[0].szPhysicalMonitorDescription = mon.get("description", "")
                self.DestroyPhysicalMonitors(1, single_array)
            except Exception:
                pass  # 忽略清理错误，避免干扰主逻辑
    
    def control_monitor_brightness(self, target_brightness_percent: int, 
                                   description: Optional[str] = None) -> dict:
        """
        控制显示器亮度（封装的公共函数）
        
        参数:
            target_brightness_percent (int): 目标亮度百分比 (0-100)
            description (str, optional): 显示器描述关键字，None 表示控制所有显示器
            
        返回:
            dict: 包含操作结果的字典
        """
        if not 0 <= target_brightness_percent <= 100:
            return {
                "success": False,
                "results": [],
                "message": f"亮度百分比必须在 0-100 之间，当前值：{target_brightness_percent}"
            }
        
        monitor_list = self.get_monitor_handles()
        
        if not monitor_list:
            return {
                "success": False,
                "results": [],
                "message": "未检测到任何支持 DDC/CI 的物理显示器"
            }
        
        # 如果需要，过滤指定显示器
        if description:
            monitor_list = [m for m in monitor_list if description in m['description']]
            if not monitor_list:
                return {
                    "success": False,
                    "results": [],
                    "message": f"未找到描述中包含 '{description}' 的显示器"
                }
        
        results = []
        success_count = 0
        
        try:
            for mon in monitor_list:
                curr, min_val, max_val = self.get_current_brightness(mon["handle"])
                if curr is None:
                    results.append({
                        "description": mon['description'],
                        "success": False,
                        "message": "无法读取亮度 (可能权限不足)"
                    })
                    continue
                
                # 计算实际亮度值
                target = int((max_val - min_val) * target_brightness_percent / 100) + min_val
                success, msg = self.set_brightness_for_monitor(mon["handle"], target)
                
                if success:
                    results.append({
                        "description": mon['description'],
                        "success": True,
                        "message": msg
                    })
                    success_count += 1
                else:
                    results.append({
                        "description": mon['description'],
                        "success": False,
                        "message": msg
                    })
            
            return {
                "success": success_count == len(monitor_list),
                "results": results,
                "message": f"操作完成。成功：{success_count}/{len(monitor_list)} 个显示器"
            }
        finally:
            self.cleanup_monitors(monitor_list)


# 全局控制器实例
_controller: Optional[MonitorController] = None


def _get_controller() -> MonitorController:
    """获取全局控制器实例"""
    global _controller
    if _controller is None:
        _controller = MonitorController()
    return _controller


# --- 兼容旧 API 的函数 ---

def get_monitor_handles():
    """获取所有物理显示器的句柄和描述（兼容旧 API）"""
    return _get_controller().get_monitor_handles()


def set_brightness_for_monitor(handle, target_brightness: int) -> tuple:
    """设置指定显示器的亮度（兼容旧 API）"""
    return _get_controller().set_brightness_for_monitor(handle, target_brightness)


def get_current_brightness(handle):
    """获取当前亮度（兼容旧 API）"""
    return _get_controller().get_current_brightness(handle)


def cleanup_monitors(monitors: list):
    """销毁物理显示器句柄（兼容旧 API）"""
    _get_controller().cleanup_monitors(monitors)


def control_monitor_brightness(target_brightness_percent: int, 
                               description: Optional[str] = None) -> dict:
    """
    控制显示器亮度（兼容旧 API）
    
    参数:
        target_brightness_percent (int): 目标亮度百分比 (0-100)
        description (str, optional): 显示器描述关键字，None 表示控制所有显示器
        
    返回:
        dict: 包含操作结果的字典
    """
    return _get_controller().control_monitor_brightness(target_brightness_percent, description)


if __name__ == "__main__":
    print("=" * 50)
    print("Windows 外接显示器亮度控制工具 (DDC/CI)")
    print("=" * 50)
    print()
    
    controller = MonitorController()
    
    if not controller.load_dll():
        sys.exit(1)
    
    # ========== 使用示例 ==========
    
    # 示例 1: 将所有显示器亮度设置为 50%
    print("【示例 1】将所有显示器亮度设置为 50%")
    result = controller.control_monitor_brightness(50)
    print(f"结果：{result['message']}")
    if not result['success']:
        for r in result['results']:
            print(f"  - {r['description']}: {r['message']}")
    print()


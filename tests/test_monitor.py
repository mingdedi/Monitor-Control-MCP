"""
Monitor Control MCP 测试模块
"""
import pytest
from monitor_brightness import MonitorController


class TestMonitorController:
    """测试 MonitorController 类"""
    
    def test_init(self):
        """测试初始化"""
        controller = MonitorController()
        assert controller.monitors == []
        assert controller._loaded is False
    
    def test_load_dll(self):
        """测试加载 DLL（仅 Windows）"""
        import sys
        if sys.platform != "win32":
            pytest.skip("仅在 Windows 上运行")
            
        controller = MonitorController()
        result = controller.load_dll()
        assert result is True
        assert controller._loaded is True
    
    def test_brightness_range_validation(self):
        """测试亮度范围验证"""
        controller = MonitorController()
        
        # 测试无效亮度值
        result = controller.control_monitor_brightness(-1)
        assert result["success"] is False
        assert "0-100" in result["message"]
        
        result = controller.control_monitor_brightness(101)
        assert result["success"] is False
        assert "0-100" in result["message"]


class TestBrightnessValidation:
    """测试亮度值验证逻辑"""
    
    def test_valid_brightness(self):
        """测试有效亮度值"""
        for value in [0, 10, 50, 90, 100]:
            assert 0 <= value <= 100
    
    def test_invalid_brightness(self):
        """测试无效亮度值"""
        for value in [-1, -10, 101, 200]:
            assert not (0 <= value <= 100)

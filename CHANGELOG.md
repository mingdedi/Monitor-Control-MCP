# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- 初始版本发布
- MCP 服务器实现，支持 3 个工具：
  - `get_monitor_info`: 获取显示器信息和当前亮度
  - `set_brightness`: 设置显示器亮度（0-100%）
  - `adjust_brightness`: 相对调整亮度
- DDC/CI 协议支持，通过 Windows dxva2.dll 实现
- 多显示器支持，可同时控制或指定特定显示器
- 自动资源管理，防止句柄泄漏
- 完整的中文文档和故障排除指南

### Changed
- 重构 `monitor_brightness.py`，使用 `MonitorController` 类管理资源
- 改进错误处理和消息提示

### Fixed
- 修复入口点函数为同步函数，兼容 MCP 协议
- 修复显示器句柄清理逻辑

## [0.1.0] - 2026-03-11

### Added
- 初始版本

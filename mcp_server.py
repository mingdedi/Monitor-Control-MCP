#!/usr/bin/env python3
"""
MCP Server for Monitor Brightness Control
让大模型通过 MCP 协议智能调节屏幕亮度
"""

import json
import sys
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from monitor_brightness import (
    control_monitor_brightness,
    get_monitor_handles,
    get_current_brightness,
    cleanup_monitors,
    set_contrast,
    get_contrast,
    # set_gain,  # 暂时禁用：部分显示器不支持 RGB 增益写入
    get_gain,
    get_all_gains,
)


app = Server("monitor-control")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """返回可用的工具列表"""
    return [
        Tool(
            name="get_monitor_info",
            description="获取所有显示器的信息，包括描述和当前亮度",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="set_brightness",
            description="设置显示器亮度。可以控制所有显示器或指定显示器。",
            inputSchema={
                "type": "object",
                "properties": {
                    "brightness": {
                        "type": "integer",
                        "description": "目标亮度百分比 (0-100)",
                        "minimum": 0,
                        "maximum": 100,
                    },
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则控制所有显示器。",
                    },
                },
                "required": ["brightness"],
            },
        ),
        Tool(
            name="adjust_brightness",
            description="相对调整显示器亮度（在当前亮度基础上增加或减少）。适合精细调节。",
            inputSchema={
                "type": "object",
                "properties": {
                    "delta": {
                        "type": "integer",
                        "description": "亮度调整幅度，正数增加亮度，负数降低亮度（-100 到 100）",
                        "minimum": -100,
                        "maximum": 100,
                    },
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。",
                    },
                },
                "required": ["delta"],
            },
        ),
        Tool(
            name="set_contrast",
            description="设置显示器对比度。可以控制所有显示器或指定显示器。",
            inputSchema={
                "type": "object",
                "properties": {
                    "contrast": {
                        "type": "integer",
                        "description": "目标对比度百分比 (0-100)",
                        "minimum": 0,
                        "maximum": 100,
                    },
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则控制所有显示器。",
                    },
                },
                "required": ["contrast"],
            },
        ),
        Tool(
            name="get_contrast",
            description="获取显示器对比度信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则获取所有显示器。",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="set_gain",
            description="设置显示器 RGB 增益。可以控制所有显示器或指定显示器。",
            inputSchema={
                "type": "object",
                "properties": {
                    "color": {
                        "type": "string",
                        "description": "颜色通道",
                        "enum": ["red", "green", "blue"],
                    },
                    "gain": {
                        "type": "integer",
                        "description": "目标增益百分比 (0-100)",
                        "minimum": 0,
                        "maximum": 100,
                    },
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则控制所有显示器。",
                    },
                },
                "required": ["color", "gain"],
            },
        ),
        Tool(
            name="get_gain",
            description="获取显示器指定颜色通道的增益信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "color": {
                        "type": "string",
                        "description": "颜色通道",
                        "enum": ["red", "green", "blue"],
                    },
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则获取所有显示器。",
                    },
                },
                "required": ["color"],
            },
        ),
        Tool(
            name="get_all_gains",
            description="获取显示器所有 RGB 增益信息（红、绿、蓝）",
            inputSchema={
                "type": "object",
                "properties": {
                    "monitor_description": {
                        "type": "string",
                        "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则获取所有显示器。",
                    },
                },
                "required": [],
            },
        ),
        # 以下工具暂时禁用：部分显示器不支持 RGB 增益写入
        # Tool(
        #     name="set_gain",
        #     description="设置显示器 RGB 增益。可以控制所有显示器或指定显示器。",
        #     inputSchema={
        #         "type": "object",
        #         "properties": {
        #             "color": {
        #                 "type": "string",
        #                 "description": "颜色通道",
        #                 "enum": ["red", "green", "blue"],
        #             },
        #             "gain": {
        #                 "type": "integer",
        #                 "description": "目标增益百分比 (0-100)",
        #                 "minimum": 0,
        #                 "maximum": 100,
        #             },
        #             "monitor_description": {
        #                 "type": "string",
        #                 "description": "可选。显示器描述关键字，用于指定特定显示器。不提供则控制所有显示器。",
        #             },
        #         },
        #         "required": ["color", "gain"],
        #     },
        # ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """执行工具调用"""

    if name == "get_monitor_info":
        return await handle_get_monitor_info()

    elif name == "set_brightness":
        brightness = arguments.get("brightness")
        monitor_desc = arguments.get("monitor_description")
        return await handle_set_brightness(brightness, monitor_desc)

    elif name == "adjust_brightness":
        delta = arguments.get("delta")
        monitor_desc = arguments.get("monitor_description")
        return await handle_adjust_brightness(delta, monitor_desc)

    elif name == "set_contrast":
        contrast = arguments.get("contrast")
        monitor_desc = arguments.get("monitor_description")
        return await handle_set_contrast(contrast, monitor_desc)

    elif name == "get_contrast":
        monitor_desc = arguments.get("monitor_description")
        return await handle_get_contrast(monitor_desc)

    elif name == "set_gain":
        color = arguments.get("color")
        gain = arguments.get("gain")
        monitor_desc = arguments.get("monitor_description")
        return await handle_set_gain(color, gain, monitor_desc)

    elif name == "get_gain":
        color = arguments.get("color")
        monitor_desc = arguments.get("monitor_description")
        return await handle_get_gain(color, monitor_desc)

    elif name == "get_all_gains":
        monitor_desc = arguments.get("monitor_description")
        return await handle_get_all_gains(monitor_desc)

    # elif name == "set_gain":
    #     # 暂时禁用：部分显示器不支持 RGB 增益写入
    #     color = arguments.get("color")
    #     gain = arguments.get("gain")
    #     monitor_desc = arguments.get("monitor_description")
    #     return await handle_set_gain(color, gain, monitor_desc)

    else:
        return [TextContent(type="text", text=f"未知工具：{name}")]


async def handle_get_monitor_info() -> list[TextContent]:
    """获取显示器信息"""
    monitors = get_monitor_handles()
    
    if not monitors:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": "未检测到任何支持 DDC/CI 的物理显示器",
            }, ensure_ascii=False, indent=2)
        )]
    
    results = []
    try:
        for mon in monitors:
            curr, min_val, max_val = get_current_brightness(mon["handle"])
            if curr is not None:
                # 计算当前亮度百分比
                brightness_percent = round((curr - min_val) / (max_val - min_val) * 100) if max_val != min_val else 0
                results.append({
                    "description": mon["description"],
                    "current_brightness": brightness_percent,
                    "min_brightness": min_val,
                    "max_brightness": max_val,
                    "raw_current": curr,
                })
            else:
                results.append({
                    "description": mon["description"],
                    "error": "无法读取亮度",
                })
        
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "monitor_count": len(results),
                "monitors": results,
            }, ensure_ascii=False, indent=2)
        )]
    finally:
        cleanup_monitors(monitors)


async def handle_set_brightness(brightness: int, monitor_desc: str = None) -> list[TextContent]:
    """设置显示器亮度"""
    if not isinstance(brightness, int) or not (0 <= brightness <= 100):
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": f"亮度必须在 0-100 之间，当前值：{brightness}",
            }, ensure_ascii=False, indent=2)
        )]
    
    result = control_monitor_brightness(brightness, monitor_desc)
    
    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def handle_adjust_brightness(delta: int, monitor_desc: str = None) -> list[TextContent]:
    """相对调整亮度"""
    if not isinstance(delta, int) or not (-100 <= delta <= 100):
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": f"调整幅度必须在 -100 到 100 之间，当前值：{delta}",
            }, ensure_ascii=False, indent=2)
        )]
    
    # 先获取当前亮度
    monitors = get_monitor_handles()
    if not monitors:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": "未检测到任何支持 DDC/CI 的物理显示器",
            }, ensure_ascii=False, indent=2)
        )]
    
    if monitor_desc:
        monitors = [m for m in monitors if monitor_desc in m["description"]]
        if not monitors:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": False,
                    "message": f"未找到描述包含 '{monitor_desc}' 的显示器",
                }, ensure_ascii=False, indent=2)
            )]
    
    results = []
    success_count = 0
    
    try:
        for mon in monitors:
            curr, min_val, max_val = get_current_brightness(mon["handle"])
            if curr is None:
                results.append({
                    "description": mon["description"],
                    "success": False,
                    "message": "无法读取亮度",
                })
                continue
            
            # 计算当前百分比
            current_percent = round((curr - min_val) / (max_val - min_val) * 100) if max_val != min_val else 0
            # 计算目标百分比
            target_percent = max(0, min(100, current_percent + delta))
            # 计算实际亮度值
            target = int((max_val - min_val) * target_percent / 100) + min_val
            
            from monitor_brightness import set_brightness_for_monitor
            success, msg = set_brightness_for_monitor(mon["handle"], target)
            
            if success:
                results.append({
                    "description": mon["description"],
                    "success": True,
                    "previous_brightness": current_percent,
                    "new_brightness": target_percent,
                    "delta": delta,
                    "message": msg,
                })
                success_count += 1
            else:
                results.append({
                    "description": mon["description"],
                    "success": False,
                    "message": msg,
                })
        
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": success_count == len(monitors),
                "results": results,
                "message": f"操作完成。成功：{success_count}/{len(monitors)} 个显示器",
            }, ensure_ascii=False, indent=2)
        )]
    finally:
        cleanup_monitors(monitors)


async def handle_set_contrast(contrast: int, monitor_desc: str = None) -> list[TextContent]:
    """设置显示器对比度"""
    if not isinstance(contrast, int) or not (0 <= contrast <= 100):
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": f"对比度必须在 0-100 之间，当前值：{contrast}",
            }, ensure_ascii=False, indent=2)
        )]

    result = set_contrast(contrast, monitor_desc)

    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def handle_get_contrast(monitor_desc: str = None) -> list[TextContent]:
    """获取显示器对比度"""
    result = get_contrast(monitor_desc)

    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def handle_set_gain(color: str, gain: int, monitor_desc: str = None) -> list[TextContent]:
    """设置显示器 RGB 增益"""
    if not isinstance(gain, int) or not (0 <= gain <= 100):
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "message": f"增益必须在 0-100 之间，当前值：{gain}",
            }, ensure_ascii=False, indent=2)
        )]

    result = set_gain(color, gain, monitor_desc)

    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def handle_get_gain(color: str, monitor_desc: str = None) -> list[TextContent]:
    """获取显示器 RGB 增益"""
    result = get_gain(color, monitor_desc)

    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def handle_get_all_gains(monitor_desc: str = None) -> list[TextContent]:
    """获取显示器所有 RGB 增益"""
    result = get_all_gains(monitor_desc)

    return [TextContent(
        type="text",
        text=json.dumps(result, ensure_ascii=False, indent=2)
    )]


async def run_server():
    """启动 MCP 服务器"""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


def main():
    """MCP 服务器入口点"""
    import asyncio
    asyncio.run(run_server())


if __name__ == "__main__":
    main()

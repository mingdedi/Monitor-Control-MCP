# 贡献指南

感谢你对 Monitor Control MCP 项目的关注！我们欢迎各种形式的贡献。

## 如何贡献

### 报告问题

如果你发现了 bug 或有功能建议，请创建 Issue 并描述：

1. **Bug 报告**:
   - 问题描述
   - 复现步骤
   - 预期行为
   - 实际行为
   - 环境信息（Windows 版本、Python 版本、显示器型号）

2. **功能建议**:
   - 功能描述
   - 使用场景
   - 实现思路（可选）

### 提交代码

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -am 'Add some feature'`
4. 推送到分支：`git push origin feature/your-feature`
5. 创建 Pull Request

### 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/your-username/monitor-control-mcp.git
cd monitor-control-mcp

# 安装 uv（如果未安装）
pip install uv

# 同步依赖
uv sync --extra dev

# 运行测试
uv run pytest
```

### 代码规范

- 遵循 PEP 8 代码风格
- 使用类型注解
- 编写清晰的文档字符串
- 为新功能添加测试

### 文档贡献

- 改进 README 中的说明
- 添加使用示例
- 完善故障排除指南
- 翻译文档

## 行为准则

- 保持友好和包容
- 尊重不同观点
- 建设性地接受批评
- 关注对社区最有利的事情

## 许可证

通过贡献代码，你同意你的贡献遵循本项目的 MIT 许可证。

---

再次感谢你的贡献！🎉

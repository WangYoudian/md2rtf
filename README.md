# md2confluence

将 Markdown 转为 Confluence 富文本，直接复制到剪贴板，打开 Confluence 按 `Ctrl+V` 粘贴即可。

## 原理

```
Markdown → markdown 库 (Python) → HTML
                                → xclip 写入系统剪贴板 (text/html)
                                → Confluence 粘贴为富文本
```

核心思路是利用系统剪贴板的 `text/html` MIME 类型。`xclip` 将转换好的 HTML 写入 X11 剪贴板后，会作为守护进程持续为各应用提供剪贴板内容。

## 环境要求

| 依赖                      | 用途                          | 安装                                                |
| ------------------------- | ----------------------------- | --------------------------------------------------- |
| **Python 3.12+**    | 运行脚本                      | 通常系统自带                                        |
| **`markdown` 库** | Markdown → HTML              | `uv pip install markdown`                         |
| **xclip**           | 写 X11 剪贴板 (`text/html`) | `sudo apt install xclip`                          |
| **uv**（可选）      | 虚拟环境管理                  | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

> 已在 `/home/bruce/workspace/.venv/` 下配置好虚拟环境，直接使用即可。

## 安装

### 1. 安装系统依赖

```bash
sudo apt install xclip
```

### 2. 安装 Python 依赖（如果尚未安装）

```bash
export PATH="$HOME/.local/bin:$PATH"
uv venv ~/workspace/.venv
source ~/workspace/.venv/bin/activate
uv pip install markdown
```

### 3. 添加到 PATH（可选）

```bash
cp ~/workspace/md2confluence ~/.local/bin/
export PATH="$HOME/.local/bin:$PATH"  # 可加到 ~/.bashrc
```

## 用法

### 从文件输入

```bash
# 直接传文件名
~/workspace/md2confluence README.md

# 或通过管道
cat some.md | ~/workspace/md2confluence
```

### 从管道输入

```bash
# 命令输出（如 diff、日志等）
git log --oneline | ~/workspace/md2confluence

# 带 Markdown 格式的字符串
echo "## Title\n\n**bold** and *italic*" | ~/workspace/md2confluence
```

### 从参数输入

```bash
~/workspace/md2confluence -p "**bold** and *italic*"
```

### 粘贴到 Confluence

1. 运行上述任一命令（终端输出 `✅ 已复制到剪贴板`）
2. 打开 Confluence 页面，按 `Ctrl+V` 粘贴

## 支持的 Markdown 语法

| 语法                                              | 说明     |
| ------------------------------------------------- | -------- |
| `# ~ ######`                                    | 标题     |
| `**bold**`、`*italic*`、`~~strikethrough~~` | 文字格式 |
| 无序/有序列表                                     | 列表     |
| `[链接](url)`                                   | 超链接   |
| `![图片](url)`                                  | 图片     |
| `` `代码` `` / ` ``` ` 代码块                   | 代码     |
| `\| 列1 \| 列2 \|`                                 | 表格     |
| `> 引用`                                        | 引用块   |
| `---`                                           | 分隔线   |
| `- [ ] 任务`                                    | 任务列表 |

## 转换效果

| 原始 Markdown         | Confluence 粘贴效果 |
| --------------------- | ------------------- |
| `# 标题`            | H1 标题             |
| `**粗体**`          | **粗体**      |
| 表格                  | 带边框样式表格      |
| 代码块` ```python ` | 灰底等宽代码块      |
| `---`               | 分隔线              |

## 目录结构

```
/home/bruce/workspace/
├── md2confluence          # Shell 入口脚本（bash）
├── md2confluence.py       # Python 转换脚本（主程序）
└── README.md              # 本文件
```

## 注意事项

- **xclip 后台进程**：每次运行后会留下一个 `xclip` 守护进程提供剪贴板服务。可用 `pkill xclip` 清理残留进程。该进程不会占用 CPU，仅占用少量内存。
- **纯文本覆盖**：系统剪贴板目前仅设置 `text/html`，纯文本内容为空。粘贴时需要确保目标应用（如 Confluence）能识别 HTML MIME 类型。
- **X11 会话**：依赖 X11 显示服务器（`DISPLAY=:0`），在纯终端（无 X）下不可用。

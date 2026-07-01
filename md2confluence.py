#!/usr/bin/env python3
"""
md2confluence - 将 Markdown 转为 Confluence 富文本并复制到剪贴板

用法：
    cat file.md | python3 md2confluence.py              # 管道读
    python3 md2confluence.py file.md                    # 文件读
    python3 md2confluence.py -p "**bold** text"         # 参数读

平台支持：
    - Linux (X11): 用 xclip
    - macOS:       用 osascript (AppleScript)
"""

import sys, os, subprocess, platform, shutil, tempfile
from pathlib import Path

# ── 确保 uv 虚拟环境中的依赖可用 ──
HERE = Path(__file__).parent.resolve()
venv_paths = [
    HERE / ".venv" / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages",
    Path.home() / "workspace" / ".venv" / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages",
]
for vp in venv_paths:
    if vp.is_dir() and str(vp) not in sys.path:
        sys.path.insert(0, str(vp))

try:
    import markdown
except ImportError:
    print("❌ 缺少依赖，运行: pip install markdown", file=sys.stderr)
    sys.exit(1)


# ── 平台检测 ──

SYSTEM = platform.system()  # "Linux" | "Darwin" | "Windows"


def convert(md_text: str) -> str:
    """将 Markdown 转为 Confluence 友好的 HTML"""
    html = markdown.markdown(
        md_text,
        extensions=[
            'extra',         # 表格、脚注、定义列表等
            'codehilite',    # 代码高亮 (fenced code)
            'tables',        # 表格
            'nl2br',         # 换行转 <br>
            'sane_lists',    # 更合理的列表
        ],
    )

    confluence_css = """
        <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               line-height: 1.6; color: #172b4d; }
        table { border-collapse: collapse; width: 100%; margin: 12px 0; }
        th, td { border: 1px solid #dfe1e6; padding: 8px 12px; text-align: left; }
        th { background-color: #f4f5f7; }
        code { background-color: #f4f5f7; border-radius: 3px; padding: 2px 6px;
               font-size: 0.9em; }
        pre { background-color: #f4f5f7; border-radius: 3px; padding: 12px;
              overflow-x: auto; }
        pre code { background: none; padding: 0; }
        img { max-width: 100%; }
        blockquote { border-left: 3px solid #dfe1e6; margin-left: 0; padding-left: 16px;
                     color: #5e6c84; }
        hr { border: none; border-top: 1px solid #dfe1e6; }
        </style>
    """

    return f"""<html>
{confluence_css}
<body>
{html}
</body>
</html>"""


# ── 平台专属剪贴板写入 ──


def _copy_macos(html_text: str) -> bool:
    """macOS: 用 osascript 将 HTML 写入系统剪贴板 text/html MIME"""
    # 对 AppleScript 转义: 双引号、反斜杠、换行
    escaped = html_text \
        .replace("\\", "\\\\") \
        .replace('"', '\\"') \
        .replace("\n", "\\n")

    script = f'set the clipboard to "{escaped}" as «class HTML»'
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, timeout=10, check=True
        )
        return True
    except Exception as e:
        print(f"⚠️  osascript 写入剪贴板出错: {e}", file=sys.stderr)
        return False


def _copy_linux(html_text: str) -> bool:
    """Linux (X11): 用 xclip 将 HTML 写入剪贴板 text/html MIME"""
    tmpdir = tempfile.mkdtemp()
    html_file = os.path.join(tmpdir, "clip.html")
    try:
        with open(html_file, "w", encoding="utf-8") as f:
            f.write(html_text)

        env = os.environ.copy()
        env['DISPLAY'] = env.get('DISPLAY', ':0')

        proc = subprocess.Popen(
            ["xclip", "-selection", "clipboard", "-t", "text/html", "-i", html_file],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        proc.wait(timeout=10)
        return True

    except FileNotFoundError:
        print("⚠️  未找到 xclip，请运行: sudo apt install xclip (Debian/Ubuntu)"
              " 或 brew install xclip (macOS Homebrew)", file=sys.stderr)
        return False
    except subprocess.TimeoutExpired:
        proc.kill()
        print("⚠️  xclip 超时", file=sys.stderr)
        return False
    except Exception as e:
        print(f"⚠️  xclip 出错: {e}", file=sys.stderr)
        return False
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)


def copy_to_clipboard(html_text: str) -> bool:
    """根据当前系统选择合适的方式写入剪贴板"""
    if SYSTEM == "Darwin":
        return _copy_macos(html_text)
    elif SYSTEM == "Linux":
        return _copy_linux(html_text)
    else:
        print(f"⚠️  不支持的操作系统: {SYSTEM}", file=sys.stderr)
        print("   当前仅支持 Linux (X11) 和 macOS", file=sys.stderr)
        return False


# ── 主程序 ──


def main():
    # 读取输入
    if len(sys.argv) > 1 and sys.argv[1] == '-p':
        md_text = ' '.join(sys.argv[2:])
    elif len(sys.argv) > 1:
        filepath = sys.argv[1]
        if filepath == '-':
            md_text = sys.stdin.read()
        else:
            md_text = Path(filepath).read_text(encoding='utf-8')
    else:
        md_text = sys.stdin.read()

    if not md_text.strip():
        print("❌ 输入为空", file=sys.stderr)
        sys.exit(1)

    # 转换并复制
    full_html = convert(md_text)
    ok = copy_to_clipboard(full_html)

    lines = md_text.count('\n') + 1
    print(f"✅ 已复制到剪贴板！前往 Confluence 按 Ctrl+V 粘贴")
    print(f"   {len(full_html)} 字符 HTML / {lines} 行 Markdown")
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()

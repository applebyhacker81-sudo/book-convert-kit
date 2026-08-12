#!/usr/bin/env python3
"""
TXT -> Markdown 转换脚本
- 自动检测文件编码（chardet，回退常见编码）
- 智能识别章节标题（第X章/第X回/Chapter X 等）
- 段落智能合并：自动判断"自然段"还是"硬换行"
- 自动生成可点击目录
- UTF-8 with BOM 输出（Windows 友好）
- 支持单文件和批量目录

用法：
  python txt_to_markdown.py "小说.txt"                    # 单文件
  python txt_to_markdown.py "小说.txt" -o "输出目录"        # 指定输出目录
  python txt_to_markdown.py --batch "书籍目录"              # 批量转换目录下所有TXT
  python txt_to_markdown.py "小说.txt" --no-toc             # 不生成目录
  python txt_to_markdown.py "小说.txt" --pattern "第[一二三四五六七八九十百千零\\d]+[章回节]"  # 自定义章节正则
"""

import os, sys, re, argparse
from pathlib import Path

__version__ = "0.1.0"

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


# ============================================================
# 1. 编码检测
# ============================================================

def detect_encoding(filepath):
    """检测文件编码，返回编码名字符串。"""
    # 优先用 chardet
    try:
        import chardet
        with open(filepath, 'rb') as f:
            raw = f.read(100000)  # 读前100KB足够判断
        result = chardet.detect(raw)
        enc = result.get('encoding', 'utf-8')
        if enc and enc.lower().replace('-', '') in ('gb2312', 'gbk', 'gb18030'):
            return 'gb18030'  # GB18030 是 GBK/GB2312 超集，向下兼容
        if enc:
            return enc
    except ImportError:
        pass

    # 回退：逐个试常见编码（GB18030 兼容 GBK/GB2312）
    encodings = ['utf-8', 'gb18030', 'utf-16', 'big5', 'latin-1']
    for enc in encodings:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                f.read(5000)
            return enc
        except (UnicodeDecodeError, UnicodeError):
            continue

    return 'utf-8'


def read_file_safe(filepath):
    """安全读取文件，返回 (文本内容, 编码)。"""
    enc = detect_encoding(filepath)
    with open(filepath, 'r', encoding=enc, errors='replace') as f:
        text = f.read()
    # 去掉 BOM 头
    if text and text[0] == '\ufeff':
        text = text[1:]
    return text, enc


# ============================================================
# 2. 章节标题识别
# ============================================================

# 默认章节正则（按优先级排列）
DEFAULT_CHAPTER_PATTERNS = [
    # 三位数字编号章：001 标题（无标点分隔，数字+空格+标题）——优先匹配
    re.compile(r'^\s*\d{3}\s+\S'),
    # 中文数字章回：第X章、第X回、第X节（支持"第一章标题"无空格和"第一章 标题"有空格两种）
    re.compile(
        r'^\s*第[ \t\u3000]*'
        r'[零一二三四五六七八九十百千万\d]+'
        r'[ \t\u3000]*[章回节部卷集篇]'
        r'(?:\s*$|[ \t\u3000]*.{1,40}$)'
    ),
    # 中文序号 + 标题：一、 二、 三、
    re.compile(r'^\s*[一二三四五六七八九十]+[、．.]'),
    # 阿拉伯数字章：Chapter 1, CHAPTER I
    re.compile(r'^\s*Chapter\s+\d+', re.IGNORECASE),
    # 罗马数字章：I. II. III.
    re.compile(r'^\s*[IVXLCDM]{1,8}[.、]\s'),
    # 纯数字章：1. 2. 3.
    re.compile(r'^\s*\d{1,3}[.、]\s+\S'),
    # Part/Book/Volume
    re.compile(r'^\s*(?:Part|Book|Volume|卷)\s+\d+', re.IGNORECASE),
    # § 符号
    re.compile(r'^\s*§\s*\d+'),
]


def is_chapter_heading(line, patterns=None):
    """判断一行是否为章节标题。返回 (是否, 匹配文本)。"""
    if patterns is None:
        patterns = DEFAULT_CHAPTER_PATTERNS

    stripped = line.strip()
    if not stripped:
        return False, ''

    # 太长的行不太可能是标题
    if len(stripped) > 60:
        return False, ''

    for pat in patterns:
        m = pat.match(stripped)
        if m:
            return True, stripped

    return False, ''


def compile_custom_pattern(pattern_str):
    """编译用户自定义的章节正则。"""
    try:
        return re.compile(pattern_str)
    except re.error as e:
        print(f'[WARN] 正则表达���无效: {pattern_str}\n  {e}')
        return None


# ============================================================
# 3. 段落智能合并
# ============================================================

def detect_line_break_style(lines):
    """
    判断文本是「自然��落」（空行分隔）还是「硬换行」（每行固定宽度）。

    规则：如果 70%+ 的非空行都没有以句号/问号/感叹号/引号结尾，
    说明行是被人为截断的（硬换行），需要合并。
    """
    non_empty = [l for l in lines if l.strip()]
    if len(non_empty) < 4:
        return 'paragraph'  # 太短无法判断，按段落处理

    # 统计以句子结束标点结尾的行
    sentence_enders = set('。！？"」』）)！”.?!\u201d')
    ended_count = 0
    for line in non_empty:
        stripped = line.rstrip()
        if stripped and stripped[-1] in sentence_enders:
            ended_count += 1

    ratio = ended_count / len(non_empty)
    if ratio < 0.6:
        return 'hard_break'  # 大多数行不是完整句子 → 硬换行
    else:
        return 'paragraph'


def join_by_language(buf):
    """根据文本语言决定 join 方式：中文占比高用空字符串，英文用空格。"""
    total_chars = sum(len(s) for s in buf)
    if total_chars == 0:
        return ''
    cjk_chars = sum(1 for s in buf for c in s if '\u4e00' <= c <= '\u9fff')
    if cjk_chars / total_chars > 0.3:
        return ''.join(buf)  # 中文不需要空格
    return ' '.join(buf)  # 英文需要空格

def merge_paragraphs(lines):
    """
    将硬换行的行合并为自然段落。
    规则：
    - 连续的非空行合并为一个段落
    - 空行保留为段落分隔
    - 短行（疑似标题）独立成段
    """
    result = []
    buf = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            # 空行：刷新缓冲区
            if buf:
                result.append(join_by_language(buf))
                buf = []
            result.append('')
            continue

        # 短行（< 15 字符）且匹配章节模式 → 独立成段
        if len(stripped) < 20:
            is_ch, _ = is_chapter_heading(stripped)
            if is_ch:
                if buf:
                    result.append(join_by_language(buf))
                    buf = []
                result.append(stripped)
                result.append('')
                continue

        # 以空格或缩进开头 → 可能是诗歌/引用，保留原样
        if line[0] in (' ', '\t', '　') and len(stripped) < 40:
            if buf:
                result.append(join_by_language(buf))
                buf = []
            result.append(stripped)
            continue

        buf.append(stripped)

    # 刷新最后的缓冲区
    if buf:
        result.append(join_by_language(buf))

    return result


# ============================================================
# 4. 目录生成
# ============================================================

def slugify(text):
    """生成锚点 ID，兼容中英文。"""
    s = text.strip().lower()
    s = re.sub(r'[^\w\u4e00-\u9fff\s-]', '', s)
    s = re.sub(r'\s+', '-', s)
    return s.strip('-')


def extract_chapters(lines, custom_pattern=None):
    """
    从文本行中提取章节信息。
    返回 [(章节标题, 起始行号), ...]
    """
    if custom_pattern:
        patterns = [custom_pattern] + DEFAULT_CHAPTER_PATTERNS
    else:
        patterns = DEFAULT_CHAPTER_PATTERNS

    chapters = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        is_ch, title = is_chapter_heading(stripped, patterns)
        if is_ch:
            chapters.append((title, i))

    return chapters


def build_toc_markdown(chapters):
    """生成目录 Markdown。"""
    if not chapters:
        return []

    lines = ['## 目录', '']
    for title, _ in chapters:
        anchor = slugify(title)
        lines.append(f'- [{title}](#{anchor})')
    lines.append('')
    lines.append('---')
    lines.append('')
    return lines


# ============================================================
# 5. 主转换逻辑
# ============================================================

def sanitize_text(text):
    """清理控制字符和 PUA 字符，防止 MD 渲染异常。"""
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    text = text.replace('\x00', '')
    text = text.replace('\ufeff', '')
    return text

def convert_txt(txt_path, output_dir=None, add_toc=True, custom_pattern=None):
    """
    将 TXT 文件转换为 Markdown。

    参数：
        txt_path: TXT 文件路径
        output_dir: 输出目录（默认同源目录）
        add_toc: 是否生成目录
        custom_pattern: 自定义章节正则（编译后的 regex 对象，可选）
    """
    txt_path = Path(txt_path)
    if isinstance(custom_pattern, str):
        custom_pattern = compile_custom_pattern(custom_pattern)
        if custom_pattern is None:
            raise ValueError("custom_pattern must be a valid regular expression")
    if not txt_path.exists():
        print(f'[ERROR] 文件不存在: {txt_path}')
        return None

    base_name = txt_path.stem
    print(f'[READ] {txt_path.name}')

    # 读取
    text, encoding = read_file_safe(txt_path)
    print(f'  编码: {encoding}')
    print(f'  字符数: {len(text):,}')

    # 分行
    raw_lines = text.split('\n')

    # 判断换行风格
    line_style = detect_line_break_style(raw_lines)
    print(f'  换行风格: {line_style}')

    # 硬换行 → 合并段落
    if line_style == 'hard_break':
        lines = merge_paragraphs(raw_lines)
        print(f'  行数: {len(raw_lines):,} → 合并后: {len(lines):,} 段')
    else:
        lines = raw_lines

    # 提取章节
    if custom_pattern:
        patterns = [custom_pattern] + DEFAULT_CHAPTER_PATTERNS
    else:
        patterns = DEFAULT_CHAPTER_PATTERNS

    chapters = extract_chapters(lines, custom_pattern=custom_pattern)

    # 过滤太密集的"假章节"（如每行都是数字编号的列表）
    if chapters and len(lines) > 50:
        avg_gap = len(lines) / len(chapters)
        if avg_gap < 3:
            # 章节太密集，只保留间隔 >= 5 行的
            filtered = []
            last_idx = -10
            for title, idx in chapters:
                if idx - last_idx >= 5:
                    filtered.append((title, idx))
                    last_idx = idx
            if len(filtered) < len(chapters) * 0.6:
                print(f'  [WARN] 章节检测过于密集({len(chapters)}个)，已过滤到 {len(filtered)} 个')
                chapters = filtered

    print(f'  检测到章节: {len(chapters)} 个')

    if not chapters:
        print('  [WARN] 未检测到章节标题，将整个文件作为一个章节输出')
        chapters = [(base_name, 0)]

    # 组装 Markdown
    md_lines = []

    # 大标题
    md_lines.append(f'# {base_name}')
    md_lines.append('')

    # 目录
    if add_toc and len(chapters) > 1:
        md_lines.extend(build_toc_markdown(chapters))

    # 正文：按章节分段
    for idx, (title, start_line) in enumerate(chapters):
        # 下一章起始行
        if idx + 1 < len(chapters):
            end_line = chapters[idx + 1][1]
        else:
            end_line = len(lines)

        # 章节内容
        chapter_lines = lines[start_line:end_line]

        # 章节标题
        md_lines.append(f'## {title}')
        md_lines.append('')

        # 章节正文（跳过头几行中的重复标题）
        body_start = 0
        for j, bline in enumerate(chapter_lines):
            stripped = bline.strip()
            if stripped == title or (
                len(stripped) > 0 and len(title) > 2 and
                stripped[:min(len(stripped), len(title))] == title[:min(len(stripped), len(title))]
            ):
                body_start = j + 1
            elif stripped:
                break

        for line in chapter_lines[body_start:]:
            stripped = line.strip()
            if stripped:
                md_lines.append(stripped)
                md_lines.append('')

        md_lines.append('')

    # 后处理：压缩多余空行
    text_out = '\n'.join(md_lines)
    text_out = sanitize_text(text_out)
    text_out = re.sub(r'\n{4,}', '\n\n\n', text_out)
    text_out = text_out.strip() + '\n'

    # 输出
    if not output_dir:
        output_dir = txt_path.parent
    else:
        output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    out_path = output_dir / f'{base_name}.md'
    out_path.write_text(text_out, encoding='utf-8-sig')

    size_kb = out_path.stat().st_size / 1024
    print(f'[DONE] {out_path.name} ({size_kb:.1f} KB, {len(chapters)} 个章节)')
    return str(out_path)


def batch_convert(input_dir, output_dir=None, **kwargs):
    """批量转换目录下所有 TXT 文件。"""
    input_dir = Path(input_dir)
    txt_files = sorted(input_dir.glob('*.txt')) + sorted(input_dir.glob('*.TXT'))

    if not txt_files:
        print(f'[WARN] 目录下没有 TXT 文件: {input_dir}')
        return

    print(f'[BATCH] 找到 {len(txt_files)} 个 TXT 文件')
    results = []
    for i, txt_file in enumerate(txt_files, 1):
        print(f'\n[{i}/{len(txt_files)}]')
        result = convert_txt(txt_file, output_dir=output_dir, **kwargs)
        if result:
            results.append(result)

    print(f'\n[BATCH DONE] 成功: {len(results)}/{len(txt_files)}')
    return results


# ============================================================
# 6. CLI
# ============================================================

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='TXT -> Markdown 转换工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python txt_to_markdown.py 小说.txt
  python txt_to_markdown.py 小说.txt -o ./output/
  python txt_to_markdown.py --batch ./books/
  python txt_to_markdown.py 小说.txt --no-toc
  python txt_to_markdown.py 小说.txt --pattern "第[一二三四五六七八九十百千零\\d]+[章回]"
        """
    )
    parser.add_argument('input', nargs='?', help='TXT 文件路径')
    parser.add_argument('-o', '--output', help='输出目录（默认同源目录）')
    parser.add_argument('--batch', help='批量模式：转换目录下所有 TXT 文件')
    parser.add_argument('--no-toc', action='store_true', help='不生成目录')
    parser.add_argument('--pattern', help='自定义章节正则表达式（覆盖默认）')

    args = parser.parse_args()

    add_toc = not args.no_toc

    # 编译自定义正则
    custom_pattern = None
    if args.pattern:
        custom_pattern = compile_custom_pattern(args.pattern)
        if custom_pattern is None:
            sys.exit(1)

    if args.batch:
        batch_convert(args.batch, output_dir=args.output,
                      add_toc=add_toc, custom_pattern=custom_pattern)
    elif args.input:
        convert_txt(args.input, output_dir=args.output,
                    add_toc=add_toc, custom_pattern=custom_pattern)
    else:
        parser.print_help()

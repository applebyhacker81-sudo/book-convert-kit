# Book Convert Kit

Local-first tools for converting books and documents that you own or are allowed to process.

当前 `v0.1.0` 只发布一个小而完整的功能：**TXT → Markdown**。它支持中文/英文章节识别、常见文本编码、硬换行段落合并、可点击目录，以及批量转换。PDF、DOCX、EPUB 和 OCR 会在后续版本逐步加入，而不是一次性塞进第一版。

## Install

No third-party dependency is required. Python 3.10 or later is recommended.

```powershell
git clone https://github.com/USER/book-convert-kit.git
cd book-convert-kit
python src/book_convert/txt_to_markdown.py "my-book.txt"
```

`chardet` is optional. If installed, it improves automatic encoding detection; otherwise the tool tries UTF-8, GB18030, UTF-16, Big5, and Latin-1 in sequence.

## Usage

```powershell
# Convert one file; output is written next to the input by default.
python src/book_convert/txt_to_markdown.py "my-book.txt"

# Write the Markdown file into a separate folder.
python src/book_convert/txt_to_markdown.py "my-book.txt" --output .\output

# Convert every TXT file in a folder.
python src/book_convert/txt_to_markdown.py --batch .\books --output .\output

# Do not add a table of contents.
python src/book_convert/txt_to_markdown.py "my-book.txt" --no-toc

# Supply a custom chapter-heading regular expression.
python src/book_convert/txt_to_markdown.py "my-book.txt" --pattern "^SCENE:\\s+.+$"
```

## Supported input conventions

- UTF-8, GB18030/GBK, UTF-16, Big5, and Latin-1 fallback decoding.
- Chinese chapter headings such as `第一章`, `第十回`, `一、`.
- English headings such as `Chapter 1`, `Part 2`, `Book III`.
- Fixed-width/hard-wrapped English text is merged into paragraphs; Chinese lines are merged without inserting spaces.

## Privacy and copyright

This repository contains only conversion code and synthetic tests. It does not provide books, download tools, site-specific extractors, or copyright circumvention instructions. Only convert files that you have the right to use.

## Development

```powershell
python -m unittest discover -s tests -v
```

See [ROADMAP.md](ROADMAP.md) for the deliberately gradual release plan.

## License

MIT. See [LICENSE](LICENSE).

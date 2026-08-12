import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from book_convert.txt_to_markdown import convert_txt


class TxtToMarkdownTests(unittest.TestCase):
    def convert(self, filename, content, *, encoding="utf-8", **kwargs):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        source = root / filename
        source.write_text(content, encoding=encoding)
        output_dir = root / "output"
        output = Path(convert_txt(source, output_dir=output_dir, **kwargs))
        return output.read_text(encoding="utf-8-sig")

    def tearDown(self):
        if hasattr(self, "temp_dir"):
            self.temp_dir.cleanup()

    def test_creates_chapters_and_table_of_contents(self):
        markdown = self.convert(
            "sample.txt",
            "第一章 起点\n\n这是第一段。\n\n第二章 终点\n\n这是第二段。\n",
        )

        self.assertIn("# sample", markdown)
        self.assertIn("## 目录", markdown)
        self.assertIn("- [第一章 起点](#第一章-起点)", markdown)
        self.assertIn("## 第一章 起点", markdown)
        self.assertIn("## 第二章 终点", markdown)

    def test_custom_chapter_pattern_is_applied(self):
        markdown = self.convert(
            "scenes.txt",
            "SCENE: Arrival\n\nThe first scene.\n\nSCENE: Departure\n\nThe second scene.\n",
            custom_pattern=r"^SCENE:\s+.+$",
        )

        self.assertIn("## SCENE: Arrival", markdown)
        self.assertIn("## SCENE: Departure", markdown)
        self.assertIn("## 目录", markdown)

    def test_gb18030_input_is_readable(self):
        markdown = self.convert(
            "gb18030.txt",
            "第一章 编码\n\n这是一段 GB18030 文本。\n",
            encoding="gb18030",
        )

        self.assertIn("## 第一章 编码", markdown)
        self.assertIn("GB18030", markdown)

    def test_english_hard_line_breaks_are_merged_with_spaces(self):
        markdown = self.convert(
            "english.txt",
            "Chapter 1\nThis is a line\nthat continues here\nand ends here.\n\nChapter 2\nA second chapter starts here.\n",
        )

        self.assertIn("This is a line that continues here and ends here.", markdown)
        self.assertIn("## Chapter 2", markdown)


if __name__ == "__main__":
    unittest.main()

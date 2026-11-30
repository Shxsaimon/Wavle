import csv
import tempfile
import unittest
from pathlib import Path

from wavle.links import (
    is_youtube_url,
    parse_url_lines,
    read_csv_urls,
    read_text_urls,
)


class YouTubeUrlTests(unittest.TestCase):
    def test_accepts_youtube_hosts_and_rejects_lookalikes(self):
        self.assertTrue(is_youtube_url("https://youtu.be/example"))
        self.assertTrue(is_youtube_url("https://www.youtube.com/watch?v=example"))
        self.assertFalse(is_youtube_url("https://youtube.com.example.org/video"))
        self.assertFalse(is_youtube_url("file:///video"))

    def test_parse_url_lines_ignores_blank_and_comment_lines(self):
        urls, invalid_lines = parse_url_lines(
            "# comment\n\nhttps://youtu.be/example\nhttps://example.org/video\n"
        )

        self.assertEqual(urls, ["https://youtu.be/example"])
        self.assertEqual(invalid_lines, [4])

    def test_reads_csv_using_the_expected_link_column(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "links.csv"
            with path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=["Link Direto YouTube"])
                writer.writeheader()
                writer.writerow({"Link Direto YouTube": "https://youtu.be/example"})

            urls, invalid_rows = read_csv_urls(path)

        self.assertEqual(urls, ["https://youtu.be/example"])
        self.assertEqual(invalid_rows, [])

    def test_reads_text_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "links.txt"
            path.write_text(
                "https://youtu.be/example\nhttps://example.org/video\n",
                encoding="utf-8",
            )

            urls, invalid_lines = read_text_urls(path)

        self.assertEqual(urls, ["https://youtu.be/example"])
        self.assertEqual(invalid_lines, [2])


if __name__ == "__main__":
    unittest.main()

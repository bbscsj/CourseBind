import json
import sys
import tempfile
import unittest
from pathlib import Path


BUNDLE = Path(__file__).resolve().parents[1] / "runtime"
sys.path.insert(0, str(BUNDLE))

from site_builder.builder import Profile, build, check


class BundleIntegrationTests(unittest.TestCase):
    def test_synthetic_course_editions_and_stale_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "course"

            def write(path, content):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                return target

            module = "02_Training_Modules/Stage_01_Example/DEMO-101"
            write("README.md", "# Synthetic course\n")
            write(
                "00_Program_Management/curriculum.json",
                json.dumps(
                    {
                        "stages": [{"id": 1, "title_zh": "範例", "title_en": "Example"}],
                        "modules": [
                            {
                                "id": "DEMO-101",
                                "stage": 1,
                                "title_zh": "示例課",
                                "title_en": "Example",
                                "hours": 1,
                            }
                        ],
                    }
                ),
            )
            handbook = write(
                f"{module}/Student_Handbook.md",
                "# Handbook\n\n"
                "[Key](../../../05_Assessment_and_Certification/Answer_Keys/DEMO-101.md)\n\n"
                "```mermaid\nflowchart LR\nA-->B\n```\n",
            )
            write("05_Assessment_and_Certification/Question_Bank/DEMO-101.md", "# Question\n")
            write(
                "05_Assessment_and_Certification/Answer_Keys/DEMO-101.md",
                "# Answer\n\nINSTRUCTOR_ONLY_SYNTHETIC_ANSWER\n",
            )
            instructor, student = Profile.load("instructor"), Profile.load("student")
            instructor_out, student_out = root / "site/instructor", root / "site/student"

            build(instructor, instructor_out, root=root, cache_dir=None)
            build(student, student_out, root=root, cache_dir=None)

            student_page = (student_out / module / "Student_Handbook.html").read_text(encoding="utf-8")
            student_home = (student_out / "index.html").read_text(encoding="utf-8")
            self.assertIn("<svg", student_page)
            self.assertIn("僅講師版", student_page)
            self.assertIn("DEMO-101", student_home)
            self.assertTrue((instructor_out / "05_Assessment_and_Certification/Answer_Keys/DEMO-101.html").is_file())
            self.assertFalse((student_out / "05_Assessment_and_Certification/Answer_Keys").exists())
            for page in student_out.rglob("*.html"):
                self.assertNotIn("INSTRUCTOR_ONLY_SYNTHETIC_ANSWER", page.read_text(encoding="utf-8"))
            self.assertEqual(check(instructor, instructor_out, root=root), [])
            self.assertEqual(check(student, student_out, root=root), [])

            handbook.write_text("# Updated handbook\n", encoding="utf-8")
            self.assertTrue(check(instructor, instructor_out, root=root))
            self.assertTrue(check(student, student_out, root=root))


if __name__ == "__main__":
    unittest.main()

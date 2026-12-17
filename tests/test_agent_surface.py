import hashlib
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
# The five files used in the real-use trial. For intentional changes, rerun
# the behavior evals or record the reason for skipping them in the release plan.
SKILL_DIGESTS = {
    "ANSWERS.md": "d6ef55b1e033e7bce5f0eace760f8f389b33e5868e174ac8ac8522b4b9b5a836",
    "PREVIEW.md": "e9e00040c96e0f18521e50d95714b5dc4bb0de8938f4fd845041caa9ad3a4c95",
    "REQUEST.md": "d1d1cde1de96a1105950932634c8965f37d7068a14eaf6fae00990a4ba1862d8",
    "SKILL.md": "50c1ed341f25be839bb46c94c919941083d9736ba8ad77d0b2847f31fa6e4477",
}
PROJECT_LINE_DIGEST = "9269f4f9e50a36a1adc384d01cd93e4268d22f99270775fa63a4ecfaaeb2b468"


class AgentSurfaceTests(unittest.TestCase):
    def test_inventory_and_content_match_trial(self):
        skill = ROOT / "skills" / "fickle"
        self.assertEqual(set(SKILL_DIGESTS), {path.name for path in skill.iterdir()})
        paths = {skill / name: digest for name, digest in SKILL_DIGESTS.items()}
        paths[ROOT / "install" / "project-agents.txt"] = PROJECT_LINE_DIGEST
        for path, digest in paths.items():
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertFalse(path.is_symlink())
                self.assertTrue(path.is_file())
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

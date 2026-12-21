import hashlib
import random
import stat
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from be_enterprise_check.judge import judge, kind_from_mode

ROOT = Path(__file__).resolve().parent.parent
SUCCESS = b"be-enterprise-check 0314595348\n"
HELP = b"be-enterprise-check <file>\nCheck one saved Belgian enterprise number.\n"
USAGE = b"usage: be-enterprise-check <file>\n"
LF = bytes([10])


def run(*args, data=None, module="be_enterprise_check", env=None):
    return subprocess.run([sys.executable, "-B", "-m", module, *args], input=data,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT, env=env)


class Tests(unittest.TestCase):
    def usage(self, *args):
        result = run(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", USAGE))

    def test_zero_arguments_usage(self): self.usage()
    def test_extra_argument_usage(self): self.usage("a", "b")
    def test_double_dash_usage(self): self.usage("--")
    def test_option_like_argument_usage(self): self.usage("-private")
    def test_newline_argument_not_copied(self): self.usage("bad" + chr(10) + "path")
    def test_exact_dash_reads_stdin(self):
        result = run("-", data=b"0314595348" + LF)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, SUCCESS, b""))
    def test_help_short(self):
        result = run("-h")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, HELP, b""))
    def test_help_long(self): self.assertEqual(run("--help").stdout, run("-h").stdout)
    def test_help_with_extra_is_usage(self): self.usage("-h", "x")
    def test_help_long_with_extra_is_usage(self): self.usage("--help", "x")
    def test_help_columns_stable(self):
        self.assertEqual(run("--help", env={"COLUMNS": "20"}).stdout,
                         run("--help", env={"COLUMNS": "80"}).stdout)
    def test_module_package_clean_sample(self):
        result = run("samples/clean.txt")
        self.assertEqual((result.returncode, result.stdout), (0, SUCCESS))
    def test_module_cli_clean_sample(self):
        result = run("samples/clean.txt", module="be_enterprise_check.cli")
        self.assertEqual((result.returncode, result.stdout), (0, SUCCESS))
    def import_module(self, name):
        result = subprocess.run([sys.executable, "-B", "-c", "import " + name], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
    def test_import_package_does_not_exit(self):
        self.import_module("be_enterprise_check")
        self.import_module("be_enterprise_check.__main__")
    def test_import_cli_does_not_exit(self): self.import_module("be_enterprise_check.cli")
    def test_symlink_mode(self):
        self.assertEqual(kind_from_mode(stat.S_IFLNK), "symlink")
        from be_enterprise_check import cli
        with patch.object(cli.sys, "argv", ["cmd", "link"]), \
             patch.object(cli.os, "lstat") as lstat, \
             patch.object(cli.os, "open") as opened, \
             patch.object(cli.sys.stdout.buffer, "write") as write:
            lstat.return_value.st_mode = stat.S_IFLNK
            self.assertEqual(cli.main(), 1)
            opened.assert_not_called()
            write.assert_called_once_with(b"error symlink\n")
    def test_regular_mode(self): self.assertEqual(kind_from_mode(stat.S_IFREG), "file")
    def test_directory_mode(self): self.assertEqual(kind_from_mode(stat.S_IFDIR), "unreadable")
    def test_fifo_mode(self): self.assertEqual(kind_from_mode(stat.S_IFIFO), "unreadable")
    def test_missing_path_unreadable(self):
        result = run("missing-file-that-does-not-exist")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"error unreadable\n", b""))
    def test_samples_directory_unreadable(self):
        result = run("samples")
        self.assertEqual((result.returncode, result.stdout), (1, b"error unreadable\n"))
        from be_enterprise_check import cli
        with patch.object(cli.sys, "argv", ["cmd", "file"]), \
             patch.object(cli.os, "lstat") as lstat, \
             patch.object(cli.os, "open", side_effect=OSError), \
             patch.object(cli.sys.stdout.buffer, "write") as write:
            lstat.return_value.st_mode = stat.S_IFREG
            self.assertEqual(cli.main(), 1)
            write.assert_called_once_with(b"error unreadable\n")
        with patch.object(cli.sys, "argv", ["cmd", "file"]), \
             patch.object(cli.os, "lstat") as lstat, \
             patch.object(cli.os, "open", return_value=123), \
             patch.object(cli.os, "read", side_effect=OSError), \
             patch.object(cli.os, "close") as close, \
             patch.object(cli.sys.stdout.buffer, "write") as write:
            lstat.return_value.st_mode = stat.S_IFREG
            self.assertEqual(cli.main(), 1)
            close.assert_called_once_with(123)
            write.assert_called_once_with(b"error unreadable\n")
    def test_same_stdout_three_forms(self):
        self.assertEqual(judge(b"0314595348"), judge(b"0314.595.348"))
        self.assertEqual(judge(b"0314595348"), judge(b"0.314.595.348"))
    def test_difference_01_neighbors_bad_check(self):
        for raw in (b"0000009600", b"0000009602"):
            self.assertEqual(judge(raw), (1, b"error bad-check\n"))
    def test_full_number_mod_97_does_not_decide(self):
        self.assertEqual(judge(b"0314595348")[0], 0)
        self.assertEqual(judge(b"0000000097")[0], 0)
    def test_check_digits_never_00(self):
        for sequence in range(97):
            prefix = f"{sequence:08d}".encode()
            suffix = f"{97 - sequence:02d}".encode()
            self.assertEqual(judge(prefix + suffix), (0, b"be-enterprise-check " + prefix + suffix + LF))
            self.assertEqual(judge(prefix + b"00"), (1, b"error bad-check\n"))
    def test_pyproject_bytes(self): self.assertEqual(hashlib.md5((ROOT / "pyproject.toml").read_bytes()).hexdigest(), "40a7d33b0e18899aa26b33eda58f24f0")
    def test_readme_bytes(self): self.assertEqual(hashlib.md5((ROOT / "README.md").read_bytes()).hexdigest(), "90a142f5e8d4ef6d0ceb28fa5340a306")
    def test_readme_problem_sentence(self): self.assertEqual((ROOT / "README.md").read_text().split("\n\n")[1], "Check one saved Belgian enterprise number offline.")
    def test_sample_bytes(self):
        for name, digest in (("clean.txt", "576f01513aad6b1e59b74d53a949a07f"), ("failing.txt", "39fbccc01ab936483b0103a8b288077a")):
            self.assertEqual(hashlib.md5((ROOT / "samples" / name).read_bytes()).hexdigest(), digest)
    def test_failure_stderr_empty(self): self.assertEqual(run("samples/failing.txt").stderr, b"")
    def test_usage_stdout_empty(self): self.assertEqual(run().stdout, b"")
    def test_help_stderr_empty(self): self.assertEqual(run("--help").stderr, b"")
    def test_seeded_fuzz_stays_one_line(self):
        rng = random.Random(3168)
        for _ in range(40):
            raw = bytes(rng.randrange(256) for _ in range(rng.randrange(66)))
            code, output = judge(raw)
            self.assertIn(code, (0, 1))
            self.assertEqual(output.count(LF), 1)
            self.assertTrue(output.endswith(LF))


CASES = {
    "sixty_five_bytes_too_large": (b"1" * 65, "too-large"),
    "sixty_four_digits_plus_lf_too_large": (b"1" * 64 + LF, "too-large"),
    "sixty_four_digits_bad_length": (b"1" * 64, "bad-length"),
    "sixty_three_digits_plus_lf_bad_length": (b"1" * 63 + LF, "bad-length"),
    "plain_with_one_lf_passes": (b"0314595348" + LF, "0314595348"),
    "hyphen_bad_char": (b"0314-595-348", "bad-char"),
    "space_bad_char": (b"0314 595 348", "bad-char"),
    "be_prefix_bad_char": (b"BE0314595348", "bad-char"),
    "lowercase_be_bad_char": (b"be0314595348", "bad-char"),
    "fullwidth_digit_bad_char": (chr(0xFF10).encode(), "bad-char"),
    "arabic_indic_digit_bad_char": (chr(0x0660).encode(), "bad-char"),
    "crlf_bad_char": (b"0314595348" + bytes([13, 10]), "bad-char"),
    "two_lf_bad_char": (b"0314595348" + LF * 2, "bad-char"),
    "nul_bad_char": (b"0314595348" + bytes([0]), "bad-char"),
    "comma_bad_char": (b"0314,595,348", "bad-char"),
    "underscore_bad_char": (b"0314_595_348", "bad-char"),
    "wrong_dot_places_bad_char": (b"03145.953.48", "bad-char"),
    "one_dot_bad_char": (b"0314.595348", "bad-char"),
    "trailing_dot_bad_char": (b"0314595348.", "bad-char"),
    "leading_dot_bad_char": (b".0314595348", "bad-char"),
    "short_dotted_bad_char": (b"314.595.348", "bad-char"),
    "double_dot_bad_char": (b"0314..595.348", "bad-char"),
    "extra_mask_digit_bad_char": (b"0.314.595.3488", "bad-char"),
    "extra_grouped_digit_bad_char": (b"0314.595.3488", "bad-char"),
    "empty_bad_length": (b"", "bad-length"),
    "lone_lf_bad_length": (LF, "bad-length"),
    "nine_digits_bad_length": (b"031459534", "bad-length"),
    "eleven_digits_bad_length": (b"03145953481", "bad-length"),
    "two_digits_bad_length": (b"00", "bad-length"),
    "plain_page2_passes": (b"0314595348", "0314595348"),
    "grouped_page2_passes": (b"0314.595.348", "0314595348"),
    "mask_page2_passes": (b"0.314.595.348", "0314595348"),
    "plain_neighbor_bad_check": (b"0314595349", "bad-check"),
    "grouped_neighbor_bad_check": (b"0314.595.349", "bad-check"),
    "remainder_zero_passes": (b"0000000097", "0000000097"),
    "grouped_remainder_zero_passes": (b"0000.000.097", "0000000097"),
    "mask_remainder_zero_passes": (b"0.000.000.097", "0000000097"),
    "all_zero_bad_check": (b"0000000000", "bad-check"),
    "mask_neighbor_bad_check": (b"0.000.000.096", "bad-check"),
    "difference_01_passes": (b"0000009601", "0000009601"),
    "remainder_one_passes": (b"0000000196", "0000000196"),
    "second_remainder_zero_passes": (b"0314590497", "0314590497"),
    "check_98_bad_check": (b"0000000098", "bad-check"),
    "check_99_bad_check": (b"0000000099", "bad-check"),
    "mask_nines_bad_check": (b"9.999.999.999", "bad-check"),
    "mask_nines_corrected_passes": (b"9.999.999.917", "9999999917"),
}


def make_case(raw, expected):
    def test(self):
        if expected[0].isdigit():
            result = (0, b"be-enterprise-check " + expected.encode() + LF)
        else:
            result = (1, b"error " + expected.encode() + LF)
        self.assertEqual(judge(raw), result)
    return test


for name, (raw, expected) in CASES.items():
    setattr(Tests, "test_" + name, make_case(raw, expected))

# be-enterprise-check

Check one saved Belgian enterprise number offline.

[![Checks](https://github.com/bde-labs/be-enterprise-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/be-enterprise-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/be-enterprise-check be-enterprise-check samples/clean.txt
pipx install git+https://github.com/bde-labs/be-enterprise-check
python3 -B -m be_enterprise_check samples/clean.txt
```

Output of `python3 -B -m be_enterprise_check samples/clean.txt` (exit code 0):

```text
be-enterprise-check 0314595348
```

Output of `python3 -B -m be_enterprise_check samples/failing.txt` (exit code 1):

```text
error bad-check
```

## What it checks

The file holds one number in one of three forms: ten ASCII digits, `dddd.ddd.ddd`, or `d.ddd.ddd.ddd`. The last two digits must equal 97 minus the first eight digits modulo 97, written as two digits. That value is 01 through 97. A saved `0314.595.348` is the same number as `0314595348`. The first eight digits are 3,145,953, the remainder is 49, and the check digits are 48.

One trailing line feed is ignored. Any other byte is rejected. A hyphen, a space, a letter, and a `BE` prefix are rejected. A dot in any other place is rejected. Any other count of digits, with no stray dot, is rejected.

## Scope and non-goals

The tool reads one saved file. It does not look up a register. It does not accept a `BE` prefix, a hyphen, or a space. It does not check the eleven-digit personal number. The nines in `9.999.999.999` are a mask, and that file fails the check digits.

## Contributing

Issues, extra fixtures, and pull requests are welcome at https://github.com/bde-labs/be-enterprise-check/issues. Run `bash check` before opening a pull request. The check is offline and uses only the Python standard library.

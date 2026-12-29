# Copyright (c) the purl authors
# SPDX-License-Identifier: MIT
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

# Visit https://github.com/package-url/packageurl-python for support and
# download.

import json
import os
from dataclasses import dataclass
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

import pytest

from packageurl import PackageURL


@dataclass
class PurlTestCase:
    description: str
    test_type: str
    input: Any
    expected_output: Optional[Any] = None
    expected_failure: bool = False
    test_group: Optional[str] = None


def load_test_case(case_dict: dict) -> PurlTestCase:
    return PurlTestCase(
        description=case_dict["description"],
        test_type=case_dict["test_type"],
        input=case_dict["input"],
        expected_output=case_dict.get("expected_output"),
        expected_failure=case_dict.get("expected_failure", False),
        test_group=case_dict.get("test_group"),
    )


def load_spec_files(spec_dir: str) -> Dict[str, List[PurlTestCase]]:
    """
    Load all JSON files from the given directory into a dictionary of test cases.
    Key = filename, Value = list of PurlTestCase objects
    """
    spec_data = {}
    for filename in os.listdir(spec_dir):
        if filename.endswith("-test.json"):
            filepath = os.path.join(spec_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                    spec_data[filename] = [load_test_case(tc) for tc in data["tests"]]
                except json.JSONDecodeError as e:
                    print(f"Error parsing {filename}: {e}")
    return spec_data


current_dir = os.path.dirname(__file__)
root_dir = os.path.abspath(os.path.join(current_dir, ".."))
spec_file_path = os.path.join(root_dir, "spec", "tests", "spec", "specification-test.json")

with open(spec_file_path, "r", encoding="utf-8") as f:
    test_cases = json.load(f)

all_tests = [load_test_case(tc) for tc in test_cases["tests"]]
parse_tests = [t for t in all_tests if t.test_type == "parse"]
build_tests = [t for t in all_tests if t.test_type == "build"]
validate_tests = [t for t in all_tests if t.test_type == "validate"]

SPEC_DIR = os.path.join(os.path.dirname(__file__), "..", "spec", "tests", "types")
# The validation cases are not part of the purl-spec test suite.
DATA_DIR = os.path.join(current_dir, "data")
spec_dict = {**load_spec_files(SPEC_DIR), **load_spec_files(DATA_DIR)}

# Invalid cases of the purl-spec v1.1.1, as (test_type, purl): reason.
GIT_NAME_REASON = "Slash in git names: https://github.com/package-url/purl-spec/pull/1057"
GIT_CASE_REASON = "git is case sensitive: https://github.com/package-url/purl-spec/pull/1101"
PYPI_REASON = "Message set as subpath, fixed after v1.1.1"
FORGEJO_PURL = "pkg:git/codeberg.org/forgejo/forgejo@a72d2c07cfca03b55371089de6aa230d8c951fa0"
INVALID_SPEC_CASES = {
    ("validate", "pkg:git/github/Package-url/purl-Spec@244fd47e07d1004f0aed9c"): GIT_CASE_REASON,
    ("parse", FORGEJO_PURL): GIT_NAME_REASON,
    ("build", FORGEJO_PURL): GIT_NAME_REASON,
    ("parse", f"{FORGEJO_PURL}#options/locale_readme.md"): GIT_NAME_REASON,
    ("build", f"{FORGEJO_PURL}#options/locale_readme.md"): GIT_NAME_REASON,
    ("parse", "pkg:pypi/My.PyPI_.--._Package@1.11.1.dev1"): PYPI_REASON,
    ("build", "pkg:pypi/my-pypi-package@1.11.1.dev1"): PYPI_REASON,
}


def get_case_description(case: PurlTestCase):
    return case.description


def get_case_marks(case: PurlTestCase):
    purl = case.expected_output if case.test_type == "build" else case.input
    reason = INVALID_SPEC_CASES.get((case.test_type, purl))
    return [pytest.mark.xfail(reason=reason, strict=True)] if reason else []


flattened_cases = []
for filename, cases in spec_dict.items():
    for case in cases:
        flattened_cases.append(
            pytest.param(filename, case.description, case, marks=get_case_marks(case))
        )

# The pinned purl-spec revision predates the CPAN type definition update in
# package-url/purl-spec#420. These old validation expectations conflict with the
# updated CpanTypeDefinition rules, which are covered in test_packageurl.py.
# Remove this once the spec submodule is refreshed (see issue #209).
STALE_CPAN_VALIDATION_CASES = {
    "pkg:cpan/Perl::Version@1.013",
    "pkg:cpan/LWP::UserAgent",
    "pkg:cpan/libwww-perl@6.76",
    "pkg:cpan/TESTUSER/Bad::Dist@1.0",
}


@pytest.mark.parametrize(
    "case",
    parse_tests,
    ids=lambda c: c.description,
)
def test_parse(case: PurlTestCase):
    if case.expected_failure:
        with pytest.raises(Exception):
            PackageURL.from_string(case.input)
    else:
        result = PackageURL.from_string(case.input)
        assert result.to_string() == case.expected_output


@pytest.mark.parametrize(
    "case",
    build_tests,
    ids=lambda c: c.description,
)
def test_build(case: PurlTestCase):
    kwargs = {
        "type": case.input.get("type"),
        "namespace": case.input.get("namespace"),
        "name": case.input.get("name"),
        "version": case.input.get("version"),
        "qualifiers": case.input.get("qualifiers"),
        "subpath": case.input.get("subpath"),
    }

    if case.expected_failure:
        with pytest.raises(Exception):
            PackageURL(**kwargs).to_string()
    else:
        purl = PackageURL(**kwargs)
        assert purl.to_string() == case.expected_output


@pytest.mark.parametrize(
    "case",
    validate_tests,
    ids=get_case_description,
)
def test_validate(case: PurlTestCase):
    run_test_case(case)


@pytest.mark.parametrize(
    "filename,description,case",
    flattened_cases,
    ids=lambda v: v[1] if isinstance(v, tuple) else str(v),
)
def test_package_type_case(filename, description, case: PurlTestCase):
    if (
        filename == "cpan-test.json"
        and case.test_type == "validation"
        and case.input in STALE_CPAN_VALIDATION_CASES
    ):
        pytest.skip("stale pre-purl-spec#420 CPAN validation expectation")
    if case.expected_failure:
        with pytest.raises(Exception):
            run_test_case(case)
    else:
        run_test_case(case)


def run_test_case(case: PurlTestCase):
    if case.test_type == "parse":
        purl = PackageURL.from_string(case.input)
        expected = case.expected_output
        assert purl.type == expected["type"]
        assert purl.namespace == expected["namespace"]
        assert purl.name == expected["name"]
        assert purl.version == expected["version"]
        if expected["qualifiers"]:
            assert purl.qualifiers == expected["qualifiers"]
        else:
            assert not purl.qualifiers
        assert purl.subpath == expected["subpath"]

    elif case.test_type == "validate":
        purl = PackageURL.from_string(case.input)
        assert purl.to_string() == case.expected_output

    elif case.test_type == "build":
        inp = case.input
        purl = PackageURL(
            type=inp["type"],
            namespace=inp["namespace"],
            name=inp["name"],
            version=inp["version"],
            qualifiers=inp.get("qualifiers"),
            subpath=inp.get("subpath"),
        )
        assert purl.to_string() == case.expected_output

    elif case.test_type == "validation":
        test_group = case.test_group
        if test_group not in ("base", "advanced"):
            raise Exception(test_group)
        strict = test_group == "base"
        messages = PackageURL.validate_string(purl=case.input, strict=strict)
        messages = [message.to_dict() for message in messages]
        if case.expected_output:
            assert messages == case.expected_output
        else:
            assert not messages

    else:
        raise ValueError(f"Unsupported test type: {case.test_type!r}")

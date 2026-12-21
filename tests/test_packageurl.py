# -*- coding: utf-8 -*-
#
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
import re
import unittest

import pytest

from packageurl import PackageURL
from packageurl import normalize
from packageurl import normalize_qualifiers


def create_test_function(
    description,
    purl,
    canonical_purl,
    is_invalid,
    type,
    name,
    namespace,
    version,
    qualifiers,
    subpath,  # NOQA
    test_func_prefix="test_purl_pkg_",
    **kwargs
):
    """
    Return a new (test function, test_name) where the test_function closed on
    test arguments. If is_error is True the tests are expected to raise an
    Exception.
    """
    if is_invalid:

        def test_purl(self):
            try:
                PackageURL.from_string(purl)
                self.fail("Should raise a ValueError")
            except ValueError:
                pass

            try:
                PackageURL.from_string(canonical_purl)
                self.fail("Should raise a ValueError")
            except ValueError:
                pass

            try:
                PackageURL(type, namespace, name, version, qualifiers, subpath)
            except ValueError:
                pass

    else:

        def test_purl(self):
            # parsing the test canonical `purl` then re-building a `purl` from these
            # parsed components should return the test canonical `purl`
            cano = PackageURL.from_string(purl)
            assert canonical_purl == cano.to_string()

            # parsing the test `purl` should return the components parsed from the
            # test canonical `purl`
            parsed = PackageURL.from_string(canonical_purl)
            assert cano.to_dict() == parsed.to_dict()

            # parsing the test `purl` then re-building a `purl` from these parsed
            # components should return the test canonical `purl`
            assert canonical_purl == parsed.to_string()

            # building a `purl` from the test components should return the test
            # canonical `purl`
            built = PackageURL(type, namespace, name, version, qualifiers, subpath)
            assert canonical_purl == built.to_string()

    # create a good function name for use in test discovery
    if not description:
        description = purl
    if is_invalid:
        test_func_prefix += "is_invalid_"
    test_name = python_safe_name(test_func_prefix + description)
    test_purl.__name__ = test_name
    test_purl.funcname = test_name
    return test_purl, test_name


def python_safe_name(s):
    """
    Return a name derived from string `s` safe to use as a Python function name.

    For example:
    >>> s = "not `\\a /`good` -safe name ??"
    >>> assert python_safe_name(s) == 'not_good_safe_name'
    """
    no_punctuation = re.compile(r"[\W_]", re.MULTILINE).sub
    s = s.lower()
    s = no_punctuation(" ", s)
    s = "_".join(s.split())
    return s


class PurlTest(unittest.TestCase):
    pass


def build_tests(clazz=PurlTest, test_file="test-suite-data.json"):
    """
    Dynamically build test methods for each purl test found in the `test_file`
    JSON file and attach a test method to the `clazz` class.
    """
    test_data_dir = os.path.join(os.path.dirname(__file__), "data")
    test_file = os.path.join(test_data_dir, test_file)

    with open(test_file) as tf:
        tests_data = json.load(tf)
    for items in tests_data:
        test_func, test_name = create_test_function(**items)
        # attach that method to the class
        setattr(clazz, test_name, test_func)


build_tests()


class NormalizePurlTest(unittest.TestCase):
    def test_normalize_qualifiers_as_string(self):
        qualifiers_as_dict = {"classifier": "sources", "repository_url": "repo.spring.io/release"}
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io/release"
        assert qualifiers_as_string == normalize_qualifiers(qualifiers_as_dict, encode=True)

    def test_normalize_qualifiers_as_dict(self):
        qualifiers_as_dict = {"classifier": "sources", "repository_url": "repo.spring.io/release"}
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io/release"
        assert qualifiers_as_dict == normalize_qualifiers(qualifiers_as_string, encode=False)

    def test_create_PackageURL_from_qualifiers_string(self):
        canonical_purl = "pkg:maven/org.apache.xmlgraphics/batik-anim@1.9.1?classifier=sources&repository_url=repo.spring.io/release"
        type = "maven"  # NOQA
        namespace = "org.apache.xmlgraphics"
        name = "batik-anim"
        version = "1.9.1"
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io/release"
        subpath = None

        purl = PackageURL(type, namespace, name, version, qualifiers_as_string, subpath)
        assert canonical_purl == purl.to_string()

    def test_create_PackageURL_from_qualifiers_dict(self):
        canonical_purl = "pkg:maven/org.apache.xmlgraphics/batik-anim@1.9.1?classifier=sources&repository_url=repo.spring.io/release"
        type = "maven"  # NOQA
        namespace = "org.apache.xmlgraphics"
        name = "batik-anim"
        version = "1.9.1"
        qualifiers_as_dict = {"classifier": "sources", "repository_url": "repo.spring.io/release"}
        subpath = None

        purl = PackageURL(type, namespace, name, version, qualifiers_as_dict, subpath)
        assert canonical_purl == purl.to_string()

    def test_normalize_encode_can_take_unicode_with_non_ascii_with_slash(self):
        uncd = "núcleo/núcleo"
        normal = normalize(
            type=uncd,
            namespace=uncd,
            name=uncd,
            version=uncd,
            qualifiers="a=" + uncd,
            subpath=uncd,
            encode=True,
        )
        expected = (
            "n%c3%bacleo/n%c3%bacleo",
            "n%C3%BAcleo/n%C3%BAcleo",
            "n%C3%BAcleo/n%C3%BAcleo",
            "n%C3%BAcleo/n%C3%BAcleo",
            "a=n%C3%BAcleo/n%C3%BAcleo",
            "n%C3%BAcleo/n%C3%BAcleo",
        )
        assert expected == normal

    def test_normalize_decode_can_take_unicode_with_non_ascii_with_slash(self):
        uncd = "núcleo/núcleo"
        normal = normalize(
            type=uncd,
            namespace=uncd,
            name=uncd,
            version=uncd,
            qualifiers="a=" + uncd,
            subpath=uncd,
            encode=False,
        )
        expected = (
            "núcleo/núcleo",
            "núcleo/núcleo",
            "núcleo/núcleo",
            "núcleo/núcleo",
            {"a": "núcleo/núcleo"},
            "núcleo/núcleo",
        )
        assert expected == normal

    def test_normalize_encode_always_reencodes(self):
        uncd = "n%c3%bacleo/n%c3%bacleo"
        normal = normalize(
            type=uncd,
            namespace=uncd,
            name=uncd,
            version=uncd,
            qualifiers="a=" + uncd,
            subpath=uncd,
            encode=True,
        )
        expected = (
            "n%25c3%25bacleo/n%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
            "a=n%25c3%25bacleo/n%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
        )
        assert expected == normal

    def test_qualifiers_must_be_key_value_pairs(self):
        purl = "pkg:maven/org.apache.xmlgraphics/batik-anim@1.9.1?this+is+not+a+key_value"
        try:
            PackageURL.from_string(purl)
            self.fail("Failed to raise exception for invalid qualifiers")
        except ValueError as ve:
            assert "Invalid qualifier. Must be a string of key=value pairs" in str(ve)

    def test_to_dict_optionally_returns_qualifiers_as_string(self):
        purl = PackageURL(
            type="maven",
            namespace="org.apache",
            name="commons-logging",
            version="12.3",
            qualifiers="this=12&that=13",
            subpath="this/is/a/path",
        )

        expected = dict(
            [
                ("type", "maven"),
                ("namespace", "org.apache"),
                ("name", "commons-logging"),
                ("version", "12.3"),
                (
                    "qualifiers",
                    dict(
                        [
                            ("that", "13"),
                            ("this", "12"),
                        ]
                    ),
                ),
                ("subpath", "this/is/a/path"),
            ]
        )
        assert expected == purl.to_dict()

        expected = dict(
            [
                ("type", "maven"),
                ("namespace", "org.apache"),
                ("name", "commons-logging"),
                ("version", "12.3"),
                ("qualifiers", "that=13&this=12"),
                ("subpath", "this/is/a/path"),
            ]
        )
        assert expected == purl.to_dict(encode=True)

    def test_to_dict_custom_empty_value(self):
        purl = PackageURL(
            type="maven",
            namespace="",
            name="commons-logging",
            version="12.3",
            qualifiers=None,
        )

        expected = dict(
            [
                ("type", "maven"),
                ("namespace", None),
                ("name", "commons-logging"),
                ("version", "12.3"),
                ("qualifiers", None),
                ("subpath", None),
            ]
        )
        assert expected == purl.to_dict()
        assert expected == purl.to_dict(empty=None)

        expected = dict(
            [
                ("type", "maven"),
                ("namespace", ""),
                ("name", "commons-logging"),
                ("version", "12.3"),
                ("qualifiers", ""),
                ("subpath", ""),
            ]
        )
        assert expected == purl.to_dict(empty="")


def test_purl_is_hashable():
    s = {PackageURL(name="hashable", type="pypi")}
    assert len(s) == 1


def test_colons_in_name_are_handled_correctly() -> None:
    p = PackageURL.from_string(
        "pkg:nuget/libiconv:%20character%20set%20conversion%20library@1.9?package-id=e11a609df352e292"
    )

    assert p.type == "nuget"
    assert p.namespace is None
    assert p.name == "libiconv: character set conversion library"
    assert p.version == "1.9"
    assert p.qualifiers == {"package-id": "e11a609df352e292"}
    assert p.subpath is None

    assert PackageURL.from_string(p.to_string()).to_string() == p.to_string()


def test_colons_in_namespace_are_handled_correctly() -> None:
    p = PackageURL.from_string(
        "pkg:nuget/an:odd:space/libiconv:%20character%20set%20conversion%20library@1.9?package-id=e11a609df352e292"
    )

    assert p.type == "nuget"
    assert p.namespace == "an:odd:space"
    assert p.name == "libiconv: character set conversion library"
    assert p.version == "1.9"
    assert p.qualifiers == {"package-id": "e11a609df352e292"}
    assert p.subpath is None

    assert PackageURL.from_string(p.to_string()).to_string() == p.to_string()


def test_encoding_stuff_with_colons_correctly() -> None:
    p = PackageURL(
        type="nuget",
        namespace="an:odd:space",
        name="libiconv: character set conversion library",
        version="1.9",
        qualifiers={"package-id": "e11a609df352e292"},
    )
    assert (
        p.to_string()
        == "pkg:nuget/an:odd:space/libiconv:%20character%20set%20conversion%20library@1.9?package-id=e11a609df352e292"
    )


def test_no_encoding_to_string():
    p = PackageURL(
        type="nuget",
        namespace="an:odd:space",
        name="libiconv: character set conversion library",
        version="1.9",
        qualifiers={"package-id": "e11a609df352e292"},
    )
    assert (
        p.to_string(encode=False)
        == "pkg:nuget/an:odd:space/libiconv: character set conversion library@1.9?package-id=e11a609df352e292"
    )


@pytest.mark.parametrize(
    "purl",
    [
        "pkg:virtual/compiler/c",
        "pkg:virtual/compiler/c@1999",
        "pkg:virtual/compiler/c-sharp",
        "pkg:virtual/compiler/c-plus-plus",
        "pkg:virtual/compiler/c-plus-plus@2014",
        "pkg:virtual/compiler/fortran",
        "pkg:virtual/compiler/rust",
        "pkg:virtual/compiler/zig",
        "pkg:virtual/interface/blas",
        "pkg:virtual/interface/lapack",
        "pkg:virtual/interface/mpi",
        "pkg:virtual/interface/openmp",
        "pkg:virtual/interface/openmp@4.5",
        # not in the spec examples: percent-encoded version
        "pkg:virtual/interface/openmp@4.5%2Bb1",
    ],
)
def test_virtual_canonical_purls_are_canonical_and_valid(purl):
    assert PackageURL.from_string(purl).to_string() == purl
    assert PackageURL.validate_string(purl, strict=True) == []
    assert PackageURL.validate_string(purl, strict=False) == []


@pytest.mark.parametrize(
    "purl, expected",
    [
        ("pkg:virtual/interface/OpenMP@4.5-RC1", "pkg:virtual/interface/openmp@4.5-rc1"),
        ("pkg:virtual/compiler/Common%20Lisp", "pkg:virtual/compiler/common-lisp"),
        # percent-encoded triplets stay uppercase and symbols are not converted
        ("pkg:virtual/compiler/C%2B%2B@1%2BB", "pkg:virtual/compiler/c%2B%2B@1%2Bb"),
    ],
)
def test_virtual_normalization(purl, expected):
    assert PackageURL.from_string(purl).to_string() == expected
    assert PackageURL.from_string(expected).to_string() == expected


def test_virtual_normalization_from_components():
    purl = PackageURL("virtual", "compiler", "Common Lisp", "ANSI")
    assert (purl.name, purl.version) == ("common-lisp", "ansi")
    raw = PackageURL("virtual", "compiler", "Common Lisp", "ANSI", normalize_purl=False)
    assert raw.name == "Common Lisp"
    assert raw.to_string() == purl.to_string() == "pkg:virtual/compiler/common-lisp@ansi"


@pytest.mark.parametrize(
    "purl, strict, severity, message",
    [
        ("pkg:virtual/c", False, "error", "Namespace is required"),
        ("pkg:virtual/runtime/java", False, "warning", "Namespace 'runtime' is not registered"),
        ("pkg:virtual/Compiler/c", False, "warning", "Namespace 'Compiler' is not registered"),
        ("pkg:virtual/compiler/c%2B%2B", False, "warning", "Name contains symbols"),
        ("pkg:virtual/compiler/c%2B%2B", True, "warning", "Name contains symbols"),
        ("pkg:virtual/compiler/common lisp", True, "warning", "Name contains spaces"),
        ("pkg:virtual/compiler/common%20lisp", True, "warning", "Name contains spaces"),
        ("pkg:virtual/compiler/Rust", True, "warning", "Name is not lowercased"),
        ("pkg:virtual/compiler/rust@1-RC", True, "warning", "Version is not lowercased"),
        ("pkg:virtual/compiler/rust?arch=arm", True, "info", "Invalid qualifiers found: arch"),
    ],
)
def test_virtual_validation(purl, strict, severity, message):
    messages = PackageURL.validate_string(purl, strict=strict)
    assert len(messages) == 1
    assert messages[0].severity == severity
    assert messages[0].message.startswith(message)

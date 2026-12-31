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

import contextlib
import json
import os
import re
import unittest

import pytest

from packageurl import PackageURL
from packageurl import ValidationSeverity
from packageurl import normalize
from packageurl import normalize_name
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
    subpath,
    test_func_prefix="test_purl_pkg_",
    **kwargs,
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

            with contextlib.suppress(ValueError):
                PackageURL(type, namespace, name, version, qualifiers, subpath)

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
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io%2Frelease"
        assert qualifiers_as_string == normalize_qualifiers(qualifiers_as_dict, encode=True)

    def test_normalize_qualifiers_as_dict(self):
        qualifiers_as_dict = {"classifier": "sources", "repository_url": "repo.spring.io/release"}
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io/release"
        assert qualifiers_as_dict == normalize_qualifiers(qualifiers_as_string, encode=False)

    def test_create_PackageURL_from_qualifiers_string(self):
        canonical_purl = "pkg:maven/org.apache.xmlgraphics/batik-anim@1.9.1?classifier=sources&repository_url=repo.spring.io%2Frelease"
        type = "maven"
        namespace = "org.apache.xmlgraphics"
        name = "batik-anim"
        version = "1.9.1"
        qualifiers_as_string = "classifier=sources&repository_url=repo.spring.io/release"
        subpath = None

        purl = PackageURL(type, namespace, name, version, qualifiers_as_string, subpath)
        assert canonical_purl == purl.to_string()

    def test_create_PackageURL_from_qualifiers_dict(self):
        canonical_purl = "pkg:maven/org.apache.xmlgraphics/batik-anim@1.9.1?classifier=sources&repository_url=repo.spring.io%2Frelease"
        type = "maven"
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
            "n%c3%bacleo%2fn%c3%bacleo",
            "n%C3%BAcleo/n%C3%BAcleo",
            "n%C3%BAcleo%2Fn%C3%BAcleo",
            "n%C3%BAcleo%2Fn%C3%BAcleo",
            "a=n%C3%BAcleo%2Fn%C3%BAcleo",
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
            "n%25c3%25bacleo%2fn%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
            "n%25c3%25bacleo%2Fn%25c3%25bacleo",
            "n%25c3%25bacleo%2Fn%25c3%25bacleo",
            "a=n%25c3%25bacleo%2Fn%25c3%25bacleo",
            "n%25c3%25bacleo/n%25c3%25bacleo",
        )
        assert expected == normal

    def test_normalize_name_strips_slashes_before_encoding(self):
        assert "foo%2Fbar" == normalize_name("/foo/bar/", None, "generic", encode=True)

    def test_name_and_version_with_slash_roundtrip(self):
        purl = PackageURL(type="generic", namespace="a", name="b/c", version="v/1")
        assert "pkg:generic/a/b%2Fc@v%2F1" == purl.to_string()
        assert purl == PackageURL.from_string(purl.to_string())

    def test_percent_escapes_are_not_lowercased(self):
        assert "pkg:brew/dvd%2Brw-tools" == PackageURL("brew", None, "DVD+rw-tools").to_string()
        assert "pkg:oci/a@b%2Fc" == PackageURL("oci", None, "a", "B/C").to_string()

    def test_case_insensitive_types_are_lowercased(self):
        purl = PackageURL.from_string("pkg:vscode-extension/Red-Hat/Java@1.0-RC")
        assert "pkg:vscode-extension/red-hat/java@1.0-rc" == purl.to_string()
        assert "pkg:otp/hex@2.1.1-RC" == PackageURL("otp", None, "Hex", "2.1.1-RC").to_string()
        assert "pkg:yocto/core/Glibc" == PackageURL("yocto", "Core", "Glibc").to_string()
        purl = PackageURL("chrome-extension", None, "DLPNGALGNEFJEIEFHMPKLPFIOHADPGLK")
        assert "pkg:chrome-extension/dlpngalgnefjeiefhmpklpfiohadpglk" == purl.to_string()

    def test_version_normalization_ignores_the_type_case(self):
        assert "1.0-rc" == PackageURL("VSCode-Extension", "a", "b", "1.0-RC").version

    def test_encoded_qualifiers_string_is_decoded(self):
        purl_string = "pkg:maven/a/b@1?repository_url=https:%2F%2Frepo.example.com%2Fm2%3Fa%3Db"
        purl = PackageURL.from_string(purl_string)
        encoded = purl.to_dict(encode=True)
        assert "repository_url=https:%2F%2Frepo.example.com%2Fm2%3Fa%3Db" == encoded["qualifiers"]
        assert purl == PackageURL(**encoded)
        assert purl_string == PackageURL(**encoded).to_string()

    def test_components_are_decoded_without_normalization(self):
        purl_string = "pkg:pypi/My%20Org/Foo_Bar@1.0%2BLocal?arch=x%2086#a%20b"
        purl = PackageURL.from_string(purl_string, normalize_purl=False)
        assert ("pypi", "My Org", "Foo_Bar", "1.0+Local", {"arch": "x 86"}, "a b") == purl
        assert PackageURL.from_string(purl_string).to_string() == purl.to_string()

    def test_encoded_path_segments_are_discarded_without_normalization(self):
        purl_string = "pkg:generic/%2Fa/%20/b@1#%2e%2e/%2e/a"
        purl = PackageURL.from_string(purl_string, normalize_purl=False)
        assert "a" == purl.namespace
        assert "a" == purl.subpath

    def test_encoded_slash_in_subpath_is_an_error(self):
        for purl_string in ("pkg:pypi/foo#..%2F..%2Fd", "pkg:pypi/foo#a%2fb/c"):
            with pytest.raises(ValueError, match="must not contain a '/' character"):
                PackageURL.from_string(purl_string)
        messages = PackageURL.validate_string(purl_string, strict=True)
        assert 1 == len(messages)
        assert ValidationSeverity.ERROR == messages[0].severity
        assert "must not contain a '/' character" in messages[0].message

    def test_whitespace_only_subpath_segment_is_kept(self):
        purl_string = "pkg:pypi/foo#a/%20/b"
        purl = PackageURL.from_string(purl_string)
        assert "a/ /b" == purl.subpath
        assert purl_string == purl.to_string()
        assert [] == PackageURL.validate_string(purl_string, strict=True)

    def test_qualifiers_string_is_kept_without_normalization(self):
        purl = PackageURL("npm", None, "a", "1", "arch=x%2086", normalize_purl=False)
        assert {"arch": "x 86"} == purl.qualifiers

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


@pytest.mark.parametrize(
    "type_, name, missing",
    [
        ("pypi", " ", "name"),
        ("pypi", "/", "name"),
        ("npm", "\t", "name"),
        ("generic", "//", "name"),
        (" ", "x", "type"),
    ],
)
def test_type_or_name_that_normalizes_to_empty_is_rejected(type_, name, missing):
    # the constructor must agree with from_string(), which rejects these values
    with pytest.raises(ValueError, match=f"{missing} is a required argument"):
        PackageURL(type=type_, name=name)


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


def test_from_string_keeps_tabs_and_newlines() -> None:
    purl = PackageURL.from_string("pkg:generic/a\tb/c\nd@1")
    assert "a\tb" == purl.namespace
    assert "c\nd" == purl.name
    assert "pkg:generic/a%09b/c%0Ad@1" == purl.to_string()


def test_from_string_ignores_whitespace_before_npm_scope() -> None:
    purl = PackageURL.from_string("pkg:npm/ @angular/core")
    assert "@angular" == purl.namespace
    assert "core" == purl.name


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


def test_validation_severity_as_string():
    assert "error" == str(ValidationSeverity.ERROR)


class UpdatePurlTest(unittest.TestCase):
    def test_update_single_components_preserves_others(self):
        purl = PackageURL.from_string(
            "pkg:maven/org.apache/commons-logging@1.2?classifier=sources#sub/path"
        )

        updated_version = purl.update(version="2.0")
        assert (
            updated_version.to_string()
            == "pkg:maven/org.apache/commons-logging@2.0?classifier=sources#sub/path"
        )
        assert purl.version == "1.2"

        updated_namespace = purl.update(namespace="org.example")
        assert (
            updated_namespace.to_string()
            == "pkg:maven/org.example/commons-logging@1.2?classifier=sources#sub/path"
        )

        updated_name = purl.update(name="commons-lang")
        assert (
            updated_name.to_string()
            == "pkg:maven/org.apache/commons-lang@1.2?classifier=sources#sub/path"
        )

        updated_qualifiers = purl.update(qualifiers={"arch": "x86_64"})
        assert (
            updated_qualifiers.to_string()
            == "pkg:maven/org.apache/commons-logging@1.2?arch=x86_64#sub/path"
        )

        updated_subpath = purl.update(subpath="other/dir")
        assert (
            updated_subpath.to_string()
            == "pkg:maven/org.apache/commons-logging@1.2?classifier=sources#other/dir"
        )

    def test_update_multiple_components_and_renormalizes_for_new_type(self):
        purl = PackageURL.from_string("pkg:generic/My_Pkg@1.0-RC")
        updated = purl.update(type="pypi", version="2.0-RC")
        assert updated.type == "pypi"
        assert updated.name == "my-pkg"
        assert updated.version == "2.0-rc"
        assert updated.to_string() == "pkg:pypi/my-pkg@2.0-rc"
        # Original instance is unchanged
        assert purl.type == "generic"
        assert purl.name == "My_Pkg"
        assert purl.version == "1.0-RC"

    def test_update_clear_optional_components_with_none_or_empty(self):
        purl = PackageURL.from_string(
            "pkg:maven/org.apache/commons-logging@1.2?classifier=sources#sub/path"
        )

        cleared = purl.update(namespace=None, version=None, qualifiers=None, subpath=None)
        assert cleared == PackageURL(type="maven", name="commons-logging")
        assert cleared.to_string() == "pkg:maven/commons-logging"

        cleared_empty = purl.update(namespace="", version="", qualifiers={}, subpath="")
        assert cleared_empty == PackageURL(type="maven", name="commons-logging")

    def test_update_no_arguments_returns_equal_copy_with_isolated_qualifiers(self):
        purl = PackageURL.from_string("pkg:generic/busybox@1.0?arch=amd64")
        copied = purl.update()
        assert copied == purl
        assert copied.qualifiers == {"arch": "amd64"}
        assert copied.qualifiers is not purl.qualifiers

    def test_update_qualifiers_string_and_bytes_inputs(self):
        purl = PackageURL.from_string("pkg:generic/busybox@1.0")
        updated = purl.update(
            version=b"2.0",
            qualifiers="repository_url=https:%2F%2Fexample.com&arch=arm64",
            subpath=b"bin/sh",
        )
        assert updated.version == "2.0"
        assert updated.qualifiers == {
            "arch": "arm64",
            "repository_url": "https://example.com",
        }
        assert updated.subpath == "bin/sh"

    def test_update_normalize_purl_false_preserves_unnormalized_and_isolates_qualifiers(self):
        purl = PackageURL("generic", "MyOrg", "My_Pkg", "1.0-RC", {"arch": "x86"})
        updated = purl.update(type="pypi", normalize_purl=False)
        assert updated.type == "pypi"
        assert updated.namespace == "MyOrg"
        assert updated.name == "My_Pkg"
        assert updated.version == "1.0-RC"
        assert updated.qualifiers == {"arch": "x86"}
        assert updated.qualifiers is not purl.qualifiers

        caller_qualifiers = {"os": "linux"}
        updated_with_dict = purl.update(qualifiers=caller_qualifiers, normalize_purl=False)
        caller_qualifiers["os"] = "windows"
        assert updated_with_dict.qualifiers == {"os": "linux"}

    def test_update_invalid_values_raise_value_error(self):
        purl = PackageURL.from_string("pkg:generic/busybox@1.0")

        for kwargs in (
            {"type": None},
            {"type": ""},
            {"type": " "},
            {"name": None},
            {"name": ""},
            {"name": "/"},
        ):
            with pytest.raises(ValueError, match="is a required argument"):
                purl.update(**kwargs)

        with pytest.raises(ValueError, match="must be a string"):
            purl.update(version=123)  # type: ignore[arg-type]

        with pytest.raises(ValueError, match="Invalid qualifier"):
            purl.update(qualifiers="not-a-key-value")

    def test_update_rejects_positional_and_unknown_arguments(self):
        purl = PackageURL.from_string("pkg:generic/busybox@1.0")

        with pytest.raises(TypeError):
            purl.update("2.0")  # type: ignore[misc]

        with pytest.raises(TypeError):
            purl.update(unknown="value")  # type: ignore[call-arg]

    def test_update_preserves_subclass(self):
        class CustomPackageURL(PackageURL):
            pass

        purl = CustomPackageURL(type="generic", name="busybox", version="1.0")
        updated = purl.update(version="2.0")
        assert isinstance(updated, CustomPackageURL)
        assert updated.version == "2.0"

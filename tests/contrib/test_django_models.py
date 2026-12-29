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

import django
from django.conf import settings

import pytest

settings.configure(
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
)
django.setup()

from django.db import connection
from django.db import models

from packageurl.contrib.django.models import PACKAGE_URL_FIELDS
from packageurl.contrib.django.models import PackageURLMixin
from packageurl.contrib.django.models import normalize_stored_package_urls


class Package(PackageURLMixin):
    class Meta:
        app_label = "tests"
        unique_together = [PACKAGE_URL_FIELDS]


@pytest.fixture
def package_table():
    with connection.schema_editor() as schema_editor:
        schema_editor.create_model(Package)
    yield
    with connection.schema_editor() as schema_editor:
        schema_editor.delete_model(Package)


def test_normalize_stored_package_urls(package_table):
    pypi = Package.objects.create(type="pypi", name="zope.interface", version="5.0RC1")
    deb = Package.objects.create(type="deb", namespace="Debian", name="Curl", version="7.50.3-1")
    maven = Package.objects.create(
        type="maven", namespace="a", name="b", qualifiers="repository_url=https://repo.com/m2"
    )
    unchanged = Package.objects.create(type="npm", namespace="@angular", name="core", subpath="a b")
    empty = Package.objects.create()

    assert [] == normalize_stored_package_urls(Package.objects.all())

    for package, expected in {
        pypi: "pkg:pypi/zope-interface@5.0rc1",
        deb: "pkg:deb/debian/curl@7.50.3-1",
        maven: "pkg:maven/a/b?repository_url=https:%2F%2Frepo.com%2Fm2",
        unchanged: "pkg:npm/%40angular/core#a%20b",
    }.items():
        assert package == Package.objects.for_package_url(expected, exact_match=True).get()
    assert empty == Package.objects.empty_package_url().get()


def test_normalize_stored_package_urls_returns_the_skipped_objects(package_table):
    duplicate = Package.objects.create(type="pypi", name="Django")
    Package.objects.create(type="pypi", name="django")
    invalid = Package.objects.create(type="npm", name="a", qualifiers="not-a-pair")
    package = Package.objects.create(type="pypi", name="Flask")

    skipped = normalize_stored_package_urls(Package.objects.all())
    assert [duplicate.pk, invalid.pk] == sorted(skipped)

    package.refresh_from_db()
    assert "flask" == package.name

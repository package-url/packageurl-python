# packageurl-python

[![PyPI version](https://img.shields.io/pypi/v/packageurl-python)](https://pypi.org/project/packageurl-python/)
[![Python versions](https://img.shields.io/pypi/pyversions/packageurl-python)](https://pypi.org/project/packageurl-python/)
[![Tests](https://github.com/package-url/packageurl-python/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/package-url/packageurl-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/package-url/packageurl-python/blob/main/mit.LICENSE)

Parse, build, and validate Package URLs in Python.

A Package URL, or "purl", identifies a software package across ecosystems with a single string, such as `pkg:pypi/django@5.2`. This library follows version 1.1.1 of the [purl specification](https://github.com/package-url/purl-spec).

- [Installation](#installation)
- [Usage](#usage)
  - [Parse a purl](#parse-a-purl)
  - [Build a purl](#build-a-purl)
  - [Validate a purl](#validate-a-purl)
- [Utilities](#utilities)
  - [URL to purl](#url-to-purl)
  - [purl to URL](#purl-to-url)
  - [Django](#django)
  - [SQLAlchemy](#sqlalchemy)
- [Support](#support)
- [Contributing](#contributing)
- [License](#license)

## Installation

```sh
pip install packageurl-python
```

Python 3.11 or later is required. The library has no dependencies.

## Usage

### Parse a purl

```pycon
>>> from packageurl import PackageURL

>>> purl = PackageURL.from_string("pkg:maven/org.apache.commons/io@1.3.4")
>>> purl
PackageURL(type='maven', namespace='org.apache.commons', name='io', version='1.3.4', qualifiers={}, subpath=None)

>>> purl.name
'io'

>>> str(purl)
'pkg:maven/org.apache.commons/io@1.3.4'

>>> purl.to_dict()
{'type': 'maven', 'namespace': 'org.apache.commons', 'name': 'io', 'version': '1.3.4', 'qualifiers': None, 'subpath': None}
```

A `ValueError` is raised when the string is not a purl.

### Build a purl

```pycon
>>> purl = PackageURL(type="pypi", name="Django_Allauth", version="65.0")
>>> purl.to_string()
'pkg:pypi/django-allauth@65.0'
```

The components are normalized following the rules of the purl type. Here, the name of a PyPI package is lowercased and its underscore replaced with a dash.

To rebuild a purl from the dictionary returned by `to_dict()`, pass its components to the `PackageURL` constructor using keyword unpacking:

```pycon
>>> components = purl.to_dict()
>>> rebuilt = PackageURL(**components)
>>> rebuilt == purl
True
```

### Validate a purl

`PackageURL.validate_string()` returns the list of the issues found in a purl string:

```pycon
>>> PackageURL.validate_string("pkg:pypi/django@5.2")
[]

>>> for message in PackageURL.validate_string("pkg:swift/Alamofire@5.4.3"):
...     print(f"{message.severity}: {message.message}")
error: Namespace is required for purl type: 'swift'
```

With `strict=True`, the purl is validated as provided, without normalizing it first, and its qualifiers are checked:

```pycon
>>> for message in PackageURL.validate_string("pkg:pypi/Django@5.2", strict=True):
...     print(f"{message.severity}: {message.message}")
warning: Name is not lowercased for purl type: 'pypi'
```

`validate()` runs the same checks on an existing `PackageURL` object. Its components are already normalized, unless it was created with `normalize_purl=False`.

## Utilities

### URL to purl

`url2purl.get_purl(url)` returns the purl inferred from a URL:

```pycon
>>> from packageurl.contrib import url2purl

>>> url2purl.get_purl("https://github.com/package-url/packageurl-python")
PackageURL(type='github', namespace='package-url', name='packageurl-python', version=None, qualifiers={}, subpath=None)
```

### purl to URL

- `purl2url.get_repo_url(purl)` returns the repository URL inferred from a purl.
- `purl2url.get_download_url(purl)` returns the download URL inferred from a purl.
- `purl2url.get_inferred_urls(purl)` returns all the URLs inferred from a purl.

```pycon
>>> from packageurl.contrib import purl2url

>>> purl2url.get_repo_url("pkg:gem/bundler@2.3.23")
'https://rubygems.org/gems/bundler/versions/2.3.23'

>>> purl2url.get_download_url("pkg:gem/bundler@2.3.23")
'https://rubygems.org/downloads/bundler-2.3.23.gem'

>>> purl2url.get_inferred_urls("pkg:gem/bundler@2.3.23")
['https://rubygems.org/gems/bundler/versions/2.3.23', 'https://rubygems.org/downloads/bundler-2.3.23.gem']
```

The URLs are built from the purl alone, without any network request: they are not guaranteed to exist.

### Django

`PackageURLMixin` is an abstract model that adds the purl fields to a Django model:

```python
from packageurl.contrib.django.models import PackageURLMixin


class Package(PackageURLMixin):
    pass


package = Package()
package.set_package_url("pkg:pypi/django@5.2")
package.save()

Package.objects.for_package_url("pkg:pypi/django@5.2")
```

`packageurl.contrib.django.filters.PackageURLFilter` filters a QuerySet by purl. It requires [django-filter](https://pypi.org/project/django-filter/).

### SQLAlchemy

`PackageURLMixin` is a declarative mixin that adds the purl columns to a SQLAlchemy model:

```sh
pip install "packageurl-python[sqlalchemy]"
```

```python
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from packageurl.contrib.sqlalchemy.mixin import PackageURLMixin


class Base(DeclarativeBase):
    pass


class Package(PackageURLMixin, Base):
    __tablename__ = "package"

    id: Mapped[int] = mapped_column(primary_key=True)


package = Package()
package.set_package_url("pkg:pypi/django@5.2")
```

## Support

Report a bug or request a feature in the [issue tracker](https://github.com/package-url/packageurl-python/issues). For questions, join the discussion on [Gitter](https://gitter.im/package-url/Lobby) or the other [purl community channels](https://github.com/package-url/purl-spec#readme).

## Contributing

See [CONTRIBUTING](https://github.com/package-url/packageurl-python/blob/main/CONTRIBUTING.rst) to set up a development environment and run the tests.

## License

[MIT](https://github.com/package-url/packageurl-python/blob/main/mit.LICENSE)

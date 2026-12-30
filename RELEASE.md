# Release instructions for `packageurl-python`

## Automated release workflow

- Create a new `release-x.x.x` branch
- Update the version in:
  - `setup.cfg`
  - `CHANGELOG.rst` (set date)
- Update `AUTHORS.rst` and `README.md` if needed
- Run all tests
- Install restview and validate that all `.rst` docs are correct
- Commit and push this branch: "chore: bump version to vx.x.x for release"
- Create a PR and merge once approved
- Tag and push that tag. This will trigger the `publish-pypi-release.yml` GitHub workflow that takes care of building the dist release files and upload those to pypi:

  ```sh
  VERSION=vx.x.x  # <- Set the new version here
  git tag --annotate $VERSION --message "Tag $VERSION"
  git push origin $VERSION
  ```

- Review the [GitHub release](https://github.com/package-url/packageurl-python/releases) created by the workflow

## Release candidates

Follow the same steps with a version such as `x.x.xrc1` and a `vx.x.xrc1` tag. The GitHub release is marked as a pre-release, and `pip` only installs the release candidate when asked for it:

```sh
pip install --pre packageurl-python
```

## PyPI Trusted Publishing

The workflow uploads to PyPI without any stored API token. The [publisher](https://pypi.org/manage/project/packageurl-python/settings/publishing/) must match these values:

- Owner: `package-url`
- Repository name: `packageurl-python`
- Workflow name: `publish-pypi-release.yml`
- Environment name: `pypi`

## Manual build

```sh
git submodule update --init  # The sdist includes the spec tests
python -m pip install build
python -m build --sdist --wheel --outdir dist/ .
```

The distribution files will be available in the local `dist/` directory.

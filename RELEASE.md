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

For a release candidate, use a `vx.x.xrc1` tag: the GitHub release is marked as a pre-release.

## Manual build

```sh
git submodule update --init  # The sdist includes the spec tests
python -m pip install build
python -m build --sdist --wheel --outdir dist/ .
```

The distribution files will be available in the local `dist/` directory.

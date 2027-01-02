# Development

Read AGENTS.md. Use Python 3.12+ and a Git checkout with at least one commit.
In a fresh virtual environment run

```sh
python -m pip install tox tox-uv build twine
tox
python -m build
python -m twine check --strict dist/*
```

Run tox with a specific interpreter using e.g. `tox -e py313`.
The default test environment uses the active Python. See _build/html for the guide.
Keep dependency minimums evidence-based. Avoid pins and speculative caps.
Use comprehensive inline annotations without stubs or py.typed.

Keep both tendril and tendril.utils implicit. Test the installed CLI outside
the checkout and verify that other namespace contributors remain importable.
Update the relevant API page, tests, interface register and CHANGELOG.md.

## Release setup

The owner configures the GitHub pypi environment with required reviewers,
disables administrator bypass and restricts deployments to release tags.
For a solo maintainer allow approval of their own deployments. Protect tag
creation and review workflow changes. Configure PyPI Trusted Publishing for
tendril-framework/tendril-utils-core, release.yml, environment pypi.
No PyPI secrets are required. Check the project in Read the Docs, attach
it to the tendril parent and verify the documentation URL in metadata.

Move Unreleased notes to a dated version, commit and push a vX.Y.Z tag on
the reviewed commit. Check the validated artifacts before approving deployment.
If required reviewers are unavailable, automated publishing stays blocked.

AI-assisted tools may help with code, documentation and review. Human
maintainers remain responsible for reviewing and accepting contributions.

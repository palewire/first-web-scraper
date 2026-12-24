# Contributing

Clone the repository and move into the directory. Then prepare the checkout:

```sh
make bootstrap
```

Install pre-commit to run quick automatic fixes against your work:

```sh
uv run pre-commit install
```

Run the fast checks, then the full local suite before opening a pull request:

```sh
make check
make verify
```

## Documentation

The tutorial is a [Sphinx](https://www.sphinx-doc.org/en/master/) site written
in Markdown in the `docs` directory. Preview it with live reload:

```sh
make docs
```

Students type the code and commands shown in the tutorial, so change them only
when you must, and test every step you touch.

A push to `main` publishes the site to Amazon S3, so ask a maintainer before
merging.

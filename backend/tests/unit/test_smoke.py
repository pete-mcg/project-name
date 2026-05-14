import local_rag


def test_package_version_exists():
    assert isinstance(local_rag.__version__, str)
    assert local_rag.__version__

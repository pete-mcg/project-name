import local_rag


def test_package__version_requested__returns_version():
    assert isinstance(local_rag.__version__, str)
    assert local_rag.__version__

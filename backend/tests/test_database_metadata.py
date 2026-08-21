from app.db.base import Base
from app.db.models import Conversation, Memory, MemoryExtractionJob, Message  # noqa: F401


def test_business_tables_do_not_define_foreign_keys() -> None:
    assert not Base.metadata.tables["conversations"].foreign_keys
    assert not Base.metadata.tables["messages"].foreign_keys
    assert not Base.metadata.tables["memories"].foreign_keys
    assert not Base.metadata.tables["memory_extraction_jobs"].foreign_keys

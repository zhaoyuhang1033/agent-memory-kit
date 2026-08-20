from app.db.base import Base
from app.db.models import Conversation, Message  # noqa: F401


def test_business_tables_do_not_define_foreign_keys() -> None:
    assert not Base.metadata.tables["conversations"].foreign_keys
    assert not Base.metadata.tables["messages"].foreign_keys

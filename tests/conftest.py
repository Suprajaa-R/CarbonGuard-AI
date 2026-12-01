import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import backend.db.session as db_session_module
from backend.db.session import Base

TEST_DB_FILE = "./test_carbonguard.db"
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_FILE}"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# Patch backend database session objects
db_session_module.engine = test_engine
db_session_module.SessionLocal = TestingSessionLocal

from backend.main import app

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[db_session_module.get_db] = override_get_db

@pytest.fixture(autouse=True)
def init_test_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except PermissionError:
            pass

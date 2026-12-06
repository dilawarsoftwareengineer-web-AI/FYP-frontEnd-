"""Create an administrator account: python -m scripts.create_admin <email>  (password from ADMIN_PASSWORD env)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import select  # noqa: E402

from app.database.models import User  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.security.passwords import hash_password, password_problems  # noqa: E402

if len(sys.argv) != 2:
    sys.exit("usage: python -m scripts.create_admin <email>")
pw = os.environ.get("ADMIN_PASSWORD", "")
if password_problems(pw):
    sys.exit("Set ADMIN_PASSWORD to a strong password")
db = SessionLocal()
if db.scalar(select(User).where(User.email == sys.argv[1].lower())):
    sys.exit("User already exists")
db.add(User(email=sys.argv[1].lower(), password_hash=hash_password(pw), role="admin"))
db.commit()
print("Admin created")

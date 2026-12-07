"""Boot a real uvicorn server for live WebSocket tests: ``python -m tests.messaging.live_server PORT``.
Environment (DATABASE_URL etc.) is supplied by the test."""
import sys

import uvicorn

from app.database import models  # noqa: F401
from app.jobs import models as _jobs  # noqa: F401
from app.messaging import models as _msg  # noqa: F401
from app.database.session import Base, engine

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    from app.main import app
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning", ws="websockets")

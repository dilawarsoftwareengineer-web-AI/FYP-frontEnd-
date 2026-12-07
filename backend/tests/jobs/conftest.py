from app.jobs import models as _jobs_models  # noqa: F401  (register background_jobs before create_all)
from app.messaging import models as _msg_models  # noqa: F401
from tests.core.conftest import *  # noqa: F401,F403  (shared env + helpers)
from tests.core.conftest import _fresh_db, db  # noqa: F401  (fixtures; underscore names are not star-exported)
from app.main import app
from app.jobs import api as jobs_api

# The integrator registers this router in main.py; tests include it if it is not there yet.
if not any(getattr(r, "path", "") == "/api/admin/jobs" for r in app.routes):
    app.include_router(jobs_api.router)

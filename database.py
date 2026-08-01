from sqlalchemy import create_engine
# create_engine -> factory function that builds a SQLAlchemy "Engine".
# The Engine is the core interface to the database — it manages the actual
# connection pool and knows how to talk to PostgreSQL (via psycopg2 driver).

from sqlalchemy.orm import sessionmaker, declarative_base
# sessionmaker      -> factory that generates new Session objects on demand.
#                      Each Session represents a single unit of work with the DB
#                      (used to query, add, update, delete, and commit).
# declarative_base  -> creates a "Base" class. Any model class (e.g. models.Blog)
#                      that inherits from this Base gets mapped to a database
#                      table automatically by SQLAlchemy.


# DATABASE_URL = "postgresql://postgres:Mumm@7783@localhost/blogdb"
# ^ This is commented out because it's WRONG — the password "Mumm@7783"
# contains a raw "@", which breaks the URL format. SQLAlchemy/psycopg2 can't
# tell where the password ends and the hostname begins, so it misreads
# "7783@localhost" as the hostname itself.

DATABASE_URL = "postgresql://postgres:Mumm%407783@localhost/blogdb"
# This is the CORRECT version.
# Format: postgresql://<username>:<password>@<host>/<database_name>
#   - postgres      -> DB username
#   - Mumm%407783   -> password, with @ safely URL-encoded as %40
#   - localhost     -> host where PostgreSQL server is running
#   - blogdb        -> name of the database to connect to
# %40 is the URL-encoded form of "@" — this keeps the URL parser from
# mistaking your password's "@" for the username/host separator.


engine = create_engine(DATABASE_URL)
# Creates the Engine object using the connection string above.
# This doesn't connect immediately — it sets up a connection pool that
# connects lazily, i.e. only when a query actually needs to run.


SessionLocal = sessionmaker(bind=engine)
# Creates a reusable "Session factory" bound to our engine.
# Every time you call SessionLocal(), you get a new independent Session
# (this is what get_db() in main.py uses per-request).


Base = declarative_base()
# The base class that all your ORM models (in models.py) will inherit from.
# SQLAlchemy uses this to keep track of every model class and its table
# structure, so it knows what tables to create via Base.metadata.create_all().
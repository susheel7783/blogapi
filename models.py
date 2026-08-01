from sqlalchemy import Column, Integer, String, Text
# Column   -> represents a single column in a database table
# Integer  -> SQL data type for whole numbers (used for the id column here)
# String   -> SQL data type for short/variable-length text (like VARCHAR)
# Text     -> SQL data type for long-form text with no strict length limit
#             (better than String for things like blog content/body)

from database import Base
# Base -> the declarative base class from database.py (created via
#         declarative_base()). Any class that inherits from Base becomes
#         a "model" that SQLAlchemy maps to an actual database table.


# ── Blog Table ────────────────────────────────────────────────────────────
class Blog(Base):
    # This class represents the "blogs" table in the database.
    # Each instance of this class = one row in that table.
    # Inheriting from Base is what registers this class with SQLAlchemy's
    # metadata, so models.Base.metadata.create_all(bind=engine) in main.py
    # knows to create this table.

    __tablename__ = "blogs"
    # Tells SQLAlchemy the actual table name to use in PostgreSQL.
    # Without this, SQLAlchemy wouldn't know what to call the table
    # (it doesn't just auto-use the class name).

    id = Column(Integer, primary_key=True, index=True)
    # id column:
    #   Integer      -> stored as a whole number
    #   primary_key  -> uniquely identifies each row (no duplicates, not null)
    #                   also auto-increments by default in PostgreSQL
    #   index=True   -> creates a database index on this column, which makes
    #                   lookups by id (e.g. WHERE id = 5) much faster

    title = Column(String)
    # title column:
    #   Stored as a String (VARCHAR in PostgreSQL).
    #   Suitable for short text like a blog post title.
    #   No max length was specified, so PostgreSQL treats it as unlimited
    #   VARCHAR — you could optionally do String(255) to cap the length.

    content = Column(Text)
    # content column:
    #   Stored as Text, meant for long-form content (a blog post body).
    #   Text is preferred over String here since blog content can be
    #   long and doesn't need a length restriction.